import html
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from src.rag_system.generation.domain.context import Context
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository import ElasticsearchSheetMusicRepository
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.rag_system.search.repository.elastic.setup.elastic_client import create_elasticsearch_client, load_config
from src.rag_system.search.repository.embedders.clamp3_music_embedder import (
    Clamp3MusicEmbedder,
    is_clamp3_available,
)
from src.rag_system.search.repository.embedders.openai_embedder import OpenAIEmbedder
from src.rag_system.generation.repository.gpt_response_generator import GPTResponseGenerator
from src.rag_system.search.repository.query_processing.gpt_filter_extractor import GPTFilterExtractor
from src.rag_system.search.repository.query_processing.gpt_query_rewriter import GPTQueryRewriter
from src.rag_system.search.repository.reranking.cross_encoder_reranker import CrossEncoderReranker


DEFAULT_INDEX_NAME = os.getenv("SHEET_MUSIC_INDEX_NAME", "music_rag_enriched")
SEMANTIC_FIELD = "semantic_field"
VECTOR_FIELD = "embedding_dense"
MUSIC_VECTOR_FIELD = "music_embedding"
PAGED_SCORE_PAGES_DIR = PROJECT_ROOT / "data" / "output" / "rendered_scores_paged" / "pages"
PAGED_SCORE_PDF_DIR = PROJECT_ROOT / "data" / "output" / "rendered_scores_paged" / "pdf"


st.set_page_config(
    page_title="Music RAG",
    page_icon="🎼",
    layout="wide",
    initial_sidebar_state="expanded",
)


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-kicker">Trabajo de Fin de Grado</div>
          <h1>Music RAG</h1>
          <p>Sistema RAG para la búsqueda semántica de partituras musicales.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg: #f7f4ef;
            --surface: #ffffff;
            --ink: #1e2528;
            --muted: #6d7479;
            --line: #e5ddd2;
            --accent: #ff4b4b;
            --green: #315f57;
        }

        .stApp {
            background: linear-gradient(180deg, #ffffff 0%, var(--bg) 100%);
            color: var(--ink);
        }

        section[data-testid="stSidebar"] {
            background: #fcfaf6;
            border-right: 1px solid var(--line);
        }

        .block-container {
            padding-top: 2.5rem;
            padding-bottom: 4rem;
            max-width: 1320px;
        }

        .hero {
            border: 1px solid #ead9c6;
            background: linear-gradient(135deg, #fff8f1 0%, #fffdf9 100%);
            border-radius: 8px;
            padding: 34px 38px;
            margin-bottom: 22px;
            box-shadow: 0 12px 28px rgba(80, 57, 40, 0.06);
        }

        .hero-kicker {
            color: #9b5635;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            margin-bottom: 12px;
            text-transform: uppercase;
        }

        .hero h1 {
            margin: 0 0 14px 0;
            font-size: 2.65rem;
            line-height: 1.05;
            color: var(--ink);
            letter-spacing: 0;
        }

        .hero p {
            margin: 0;
            color: var(--muted);
            max-width: 680px;
            font-size: 1.06rem;
            line-height: 1.55;
        }

        .status-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin: 8px 0 24px 0;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            border: 1px solid var(--line);
            border-radius: 999px;
            padding: 7px 12px;
            background: rgba(255,255,255,0.76);
            color: #283136;
            font-size: 0.88rem;
        }

        .answer-box {
            border: 1px solid #cfe1d8;
            background: #f7fcf9;
            border-radius: 8px;
            padding: 24px 26px;
            margin: 28px 0 28px 0;
        }

        .answer-box h2 {
            color: var(--green);
            margin-top: 0;
        }

        .result-card {
            border-top: 1px solid var(--line);
            padding: 26px 0 18px 0;
        }

        .result-head {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 16px;
        }

        .rank-badge {
            background: #263c43;
            color: white;
            border-radius: 999px;
            min-width: 42px;
            height: 42px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
        }

        .meta-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin: 10px 0 12px 0;
        }

        .meta-chip {
            border: 1px solid var(--line);
            border-radius: 999px;
            padding: 7px 12px;
            background: #fffdf9;
            font-size: 0.88rem;
        }

        .body-copy {
            color: #30383b;
            line-height: 1.55;
            margin-bottom: 8px;
        }

        .score-page {
            width: 100%;
            border: 1px solid var(--line);
            border-radius: 8px;
            margin: 10px 0 18px 0;
            background: white;
        }

        .abc-code {
            background: #fbfaf7;
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 14px;
            overflow-x: auto;
            font-family: Consolas, monospace;
            font-size: 0.86rem;
            white-space: pre-wrap;
        }

        div[data-testid="stTextArea"] textarea {
            border-radius: 8px;
            border: 1px solid var(--line);
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 8px;
        }

        .stButton > button {
            min-height: 44px;
            font-weight: 700;
        }

        @media (max-width: 760px) {
            .block-container {
                padding-top: 1.3rem;
            }
            .hero {
                padding: 24px 20px;
            }
            .hero h1 {
                font-size: 2rem;
            }
            .result-head {
                flex-direction: column;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner=False)
def init_repository(index_name: str) -> ElasticsearchSheetMusicRepository:
    env_file = PROJECT_ROOT / "elastic-start-local" / ".env"
    load_dotenv(PROJECT_ROOT / ".env")
    config = load_config(env_file)
    client = create_elasticsearch_client(config)
    return ElasticsearchSheetMusicRepository(
        client=client,
        index_name=index_name,
        semantic_field=SEMANTIC_FIELD,
        vector_field=VECTOR_FIELD,
    )


@st.cache_resource(show_spinner=False)
def init_dense_embedder() -> OpenAIEmbedder:
    return OpenAIEmbedder(model_name="text-embedding-3-small")


@st.cache_resource(show_spinner=False)
def init_filter_extractor() -> GPTFilterExtractor:
    return GPTFilterExtractor(
        model_name="gpt-4.1-mini",
        response_schema=SearchFilters,
        temperature=0.0,
        request_timeout=30,
    )


@st.cache_resource(show_spinner=False)
def init_query_rewriter() -> GPTQueryRewriter:
    return GPTQueryRewriter(
        model_name=os.getenv("QUERY_REWRITER_MODEL", "gpt-4.1-mini"),
        temperature=0.0,
        request_timeout=30,
    )


@st.cache_resource(show_spinner=False)
def init_music_embedder() -> Clamp3MusicEmbedder:
    clamp3_root = os.getenv("CLAMP3_ROOT")
    if not is_clamp3_available(clamp3_root):
        raise RuntimeError(
            "CLaMP3 is not configured. Set CLAMP3_ROOT to a valid CLaMP3 installation."
        )

    return Clamp3MusicEmbedder(
        clamp3_root=clamp3_root,
        python_executable=os.getenv("CLAMP3_PYTHON", sys.executable),
        model_name=os.getenv("CLAMP3_MODEL_NAME", "clamp3"),
    )


@st.cache_resource(show_spinner=False)
def init_reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker()


@st.cache_resource(show_spinner=False)
def init_response_generator() -> GPTResponseGenerator:
    return GPTResponseGenerator(
        model_name=os.getenv("RAG_GENERATOR_MODEL", "gpt-4.1-mini"),
        temperature=0.0,
        request_timeout=45,
    )


def get_index_count(repository: ElasticsearchSheetMusicRepository, index_name: str) -> int | None:
    try:
        response = repository._client.count(index=index_name)  # noqa: SLF001
    except Exception:
        return None
    count = response.get("count")
    return int(count) if isinstance(count, int) else None


def build_modes(use_lexical: bool, use_semantic: bool) -> tuple[TextSearchMode, ...]:
    modes: list[TextSearchMode] = []
    if use_lexical:
        modes.append(TextSearchMode.LEXICAL)
    if use_semantic:
        modes.append(TextSearchMode.SEMANTIC)
    return tuple(modes)


def infer_length_filter_from_query(query_text: str) -> str | None:
    normalized = query_text.lower()
    normalized = (
        normalized.replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ñ", "n")
    )
    tokens = set(re.findall(r"[a-z]+", normalized))
    if tokens & {"corta", "corto", "breve", "pequena", "pequeno", "short"}:
        return "short"
    if tokens & {"larga", "largo", "long"}:
        return "long"
    if tokens & {"media", "medio", "mediana", "mediano", "medium"}:
        return "medium"
    return None


def extract_filters(query: Query, show_debug: bool) -> SearchFilters | None:
    try:
        filters = init_filter_extractor().extract(query)
    except Exception as exc:
        if show_debug:
            st.warning(f"No se pudieron extraer filtros: {exc}")
        filters = SearchFilters()

    inferred_length = infer_length_filter_from_query(query.value)
    if inferred_length and filters.length_category is None:
        filters.length_category = inferred_length

    return None if filters.is_empty() else filters


def rewrite_query_for_retrieval(query: Query, show_debug: bool) -> Query:
    try:
        rewritten = init_query_rewriter().rewrite(query)
    except Exception as exc:
        if show_debug:
            st.warning(f"No se pudo reescribir la consulta: {exc}")
        return query

    if show_debug and rewritten.value != query.value:
        st.caption(f"Query reescrita para recuperación: {rewritten.value}")
    return rewritten


def format_artists(artists: Iterable[str]) -> str:
    return ", ".join(artist for artist in artists if artist) or "Artista desconocido"


def clean_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def meta_pill(label: str, value: object) -> str:
    text = clean_value(value)
    if not text:
        return ""
    return (
        '<span class="meta-pill">'
        f"<strong>{html.escape(label)}:</strong>&nbsp;{html.escape(text)}"
        "</span>"
    )


SPANISH_QUERY_HINTS = {
    "algo",
    "busco",
    "buscame",
    "búscame",
    "cancion",
    "canción",
    "compas",
    "compás",
    "con",
    "corta",
    "dame",
    "dificil",
    "difícil",
    "encuentra",
    "encuentrame",
    "encuéntrame",
    "facil",
    "fácil",
    "fiesta",
    "larga",
    "lenta",
    "melancolica",
    "melancólica",
    "necesito",
    "para",
    "partitura",
    "pieza",
    "quiero",
    "rapida",
    "rápida",
    "recomienda",
    "recomiendame",
    "recomiéndame",
    "romantica",
    "romántica",
    "sin",
    "sencilla",
    "tonalidad",
    "tocar",
    "triste",
    "una",
}
SPANISH_CATEGORY_VALUES = {
    "beginner": "principiante",
    "easy": "fácil",
    "intermediate": "intermedia",
    "upper_intermediate": "intermedia alta",
    "advanced": "avanzada",
    "short": "corta",
    "medium": "media",
    "long": "larga",
    "slow": "lento",
    "moderate": "moderado",
    "fast": "rápido",
}


def detect_display_language(query_text: str) -> str:
    normalized = query_text.lower()
    normalized_ascii = (
        normalized.replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ñ", "n")
    )
    tokens = set(re.findall(r"[a-záéíóúñ]+", normalized))
    ascii_tokens = set(re.findall(r"[a-z]+", normalized_ascii))
    if any(character in normalized for character in "áéíóúñ¿¡"):
        return "es"
    if tokens & SPANISH_QUERY_HINTS or ascii_tokens & SPANISH_QUERY_HINTS:
        return "es"
    return "en"


def display_category(value: object, display_language: str) -> object:
    if display_language != "es" or value is None:
        return value
    text_value = str(value)
    return SPANISH_CATEGORY_VALUES.get(text_value.lower(), value)


@st.cache_data(show_spinner=False)
def translate_to_spanish_for_display(text_value: str) -> str:
    model = ChatOpenAI(
        model=os.getenv("RAG_DISPLAY_TRANSLATOR_MODEL", "gpt-4.1-mini"),
        temperature=0.0,
        timeout=30,
    )
    response = model.invoke(
        [
            SystemMessage(
                content=(
                    "Translate the text to Spanish for display in a sheet-music search demo. "
                    "Preserve song titles, artist names, IDs, musical symbols, keys, meters, and proper nouns. "
                    "Do not add explanations, formatting, or extra content."
                )
            ),
            HumanMessage(content=text_value),
        ]
    )
    content = response.content
    if isinstance(content, str):
        return content.strip() or text_value
    return text_value


def display_text(text_value: str, display_language: str) -> str:
    if display_language != "es" or not text_value:
        return text_value
    try:
        return translate_to_spanish_for_display(text_value)
    except Exception:
        return text_value


def resolve_project_path(path_value: str) -> Path | None:
    if not path_value:
        return None

    path = Path(path_value)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path if path.exists() else None


def normalize_asset_name(value: str) -> str:
    normalized = value.strip().replace(" ", "_")
    normalized = re.sub(r"[\\/:*?\"<>|]", "_", normalized)
    normalized = re.sub(r"_+", "_", normalized)
    return normalized


def comparable_asset_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def find_rendered_asset(title: str, directory: Path, suffix: str) -> Path | None:
    if not title:
        return None

    candidates = [
        directory / f"{normalize_asset_name(title)}{suffix}",
        directory / f"{normalize_asset_name(title.lstrip(chr(39)))}{suffix}",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    expected = comparable_asset_key(Path(normalize_asset_name(title)).stem)
    if not expected:
        return None

    for candidate in directory.glob(f"*{suffix}"):
        if comparable_asset_key(candidate.stem) == expected:
            return candidate
    return None


def page_sort_key(path: Path) -> tuple[int, str]:
    match = re.search(r"(\d+)", path.stem)
    page_number = int(match.group(1)) if match else 0
    return page_number, path.name


def find_rendered_page_paths(title: str, directory: Path) -> list[Path]:
    if not title or not directory.exists():
        return []

    expected = comparable_asset_key(Path(normalize_asset_name(title)).stem)
    if not expected:
        return []

    direct_dirs = [
        directory / normalize_asset_name(title),
        directory / normalize_asset_name(title.lstrip(chr(39))),
    ]
    for candidate_dir in direct_dirs:
        if candidate_dir.exists() and candidate_dir.is_dir():
            pages = sorted(candidate_dir.glob("page_*.png"), key=page_sort_key)
            if pages:
                return pages

    for candidate_dir in directory.iterdir():
        if not candidate_dir.is_dir():
            continue
        if comparable_asset_key(candidate_dir.name) == expected:
            pages = sorted(candidate_dir.glob("page_*.png"), key=page_sort_key)
            if pages:
                return pages

    return []


def resolve_score_pdf(sheet) -> Path | None:
    paged_pdf = find_rendered_asset(sheet.title, PAGED_SCORE_PDF_DIR, ".pdf")
    if paged_pdf is not None:
        return paged_pdf

    explicit = resolve_project_path(sheet.score_pdf_path)
    if explicit is not None:
        return explicit

    return find_rendered_asset(
        sheet.title,
        PROJECT_ROOT / "data" / "output" / "rendered_scores" / "pdf",
        ".pdf",
    )


def resolve_score_pages(sheet) -> list[Path]:
    paged_images = find_rendered_page_paths(sheet.title, PAGED_SCORE_PAGES_DIR)
    if paged_images:
        return paged_images

    explicit_pages = []
    for image_path in sheet.score_page_image_paths:
        resolved = resolve_project_path(image_path)
        if resolved is not None:
            explicit_pages.append(resolved)
    if explicit_pages:
        return explicit_pages

    fallback_png = find_rendered_asset(
        sheet.title,
        PROJECT_ROOT / "data" / "output" / "rendered_scores" / "png",
        ".png",
    )
    return [fallback_png] if fallback_png is not None else []


def safe_download_name(title: str, suffix: str) -> str:
    stem = normalize_asset_name(title or "sheet_music").strip("_") or "sheet_music"
    return f"{stem}{suffix}"


def youtube_watch_url(youtube_id: str) -> str:
    value = (youtube_id or "").strip()
    if not value:
        return ""
    if value.startswith(("http://", "https://")):
        return value
    return f"https://www.youtube.com/watch?v={value}"


def render_abc_player(abc_content: str, element_id: str, height: int = 230) -> None:
    abc_json = json.dumps(abc_content)
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", element_id)
    root_id = f"audio-root-{safe_id}"
    paper_id = f"audio-paper-{safe_id}"
    controls_id = f"audio-controls-{safe_id}"
    status_id = f"audio-status-{safe_id}"
    restart_id = f"audio-restart-{safe_id}"
    reload_id = f"audio-reload-{safe_id}"
    html_payload = f"""
    <div id="{root_id}" style="font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;">
      <style>
        #{root_id} .abcjs-inline-audio {{
          width: 100%;
          max-width: 820px;
          margin-bottom: 8px;
        }}
        #{root_id} .abcjs-inline-audio button {{
          min-height: 32px;
          margin-right: 4px;
        }}
        #{root_id} .audio-actions {{
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
          margin: 8px 0;
        }}
        #{root_id} .audio-action {{
          border: 1px solid #d8cfc2;
          border-radius: 6px;
          background: #fffaf4;
          color: #17212b;
          cursor: pointer;
          font-size: 13px;
          padding: 7px 11px;
        }}
        #{root_id} .audio-action:hover {{
          background: #fff1df;
        }}
      </style>
      <div id="{controls_id}"></div>
      <div class="audio-actions">
        <button id="{restart_id}" class="audio-action" type="button">Volver al inicio</button>
        <button id="{reload_id}" class="audio-action" type="button">Reiniciar audio</button>
      </div>
      <div id="{status_id}" style="margin-top:8px;color:#6d7479;font-size:13px;">
        Pulsa Play para escuchar una síntesis MIDI generada desde el ABC.
      </div>
      <div id="{paper_id}" style="display:none;"></div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/abcjs@6.2.2/dist/abcjs-basic-min.js"></script>
    <script>
      const abc = {abc_json};
      let visualObj = null;
      let synthControl = null;

      function setStatus(text) {{
        document.getElementById("{status_id}").innerText = text;
      }}

      function setupAudio() {{
        document.getElementById("{paper_id}").innerHTML = "";
        document.getElementById("{controls_id}").innerHTML = "";
        visualObj = ABCJS.renderAbc("{paper_id}", abc, {{
          responsive: "resize",
          staffwidth: 760
        }})[0];
        synthControl = new ABCJS.synth.SynthController();
        synthControl.load("#{controls_id}", null, {{
          displayLoop: true,
          displayRestart: true,
          displayPlay: true,
          displayProgress: true,
          displayWarp: true
        }});
        const createSynth = new ABCJS.synth.CreateSynth();
        return createSynth.init({{ visualObj: visualObj }}).then(function() {{
          return synthControl.setTune(visualObj, false, {{
            chordsOff: false
          }});
        }});
      }}

      setupAudio().then(function() {{
        setStatus("Audio listo. Puedes usar Play, pausa, progreso, loop o volver al inicio.");
      }}).catch(function(error) {{
        setStatus("No se pudo generar audio para este ABC: " + error);
      }});

      document.getElementById("{restart_id}").addEventListener("click", function() {{
        if (!synthControl || !visualObj) {{
          setStatus("El audio todavía no está listo.");
          return;
        }}
        try {{
          if (typeof synthControl.restart === "function") {{
            synthControl.restart();
            setStatus("Audio colocado al inicio. Pulsa Play para escucharlo desde el principio.");
          }} else {{
            synthControl.setTune(visualObj, false, {{ chordsOff: false }}).then(function() {{
              setStatus("Audio colocado al inicio. Pulsa Play para escucharlo desde el principio.");
            }});
          }}
        }} catch (error) {{
          setStatus("No se pudo volver al inicio: " + error);
        }}
      }});

      document.getElementById("{reload_id}").addEventListener("click", function() {{
        setStatus("Reiniciando audio...");
        setupAudio().then(function() {{
          setStatus("Audio reiniciado. Pulsa Play para escucharlo.");
        }}).catch(function(error) {{
          setStatus("No se pudo reiniciar el audio: " + error);
        }});
      }});
    </script>
    """
    st.components.v1.html(html_payload, height=height, scrolling=False)


def render_result(
    result: RetrievedSheetMusic,
    rank: int,
    show_scores: bool,
    display_language: str,
) -> None:
    sheet = result.sheet_music
    title = sheet.title or result.document_id
    artists = format_artists(sheet.artists)

    score_bits = []
    if show_scores and result.rerank_score is not None:
        score_bits.append(f"rerank {result.rerank_score:.3f}")
    if show_scores and result.retrieval_score is not None:
        score_bits.append(f"retrieval {result.retrieval_score:.3f}")

    metadata = [
        meta_pill("Género", sheet.genre),
        meta_pill("Dificultad", display_category(sheet.difficulty, display_language)),
        meta_pill("Score", sheet.difficulty_score),
        meta_pill("Compás", sheet.meter),
        meta_pill("Tonalidad", sheet.key_signature),
        meta_pill("Tempo", sheet.tempo_bpm or display_category(sheet.tempo_category, display_language)),
        meta_pill("Compases", sheet.measure_count or None),
        meta_pill("Longitud", display_category(sheet.length_category, display_language)),
    ]

    st.markdown('<div class="result-card">', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="result-head">
          <div>
            <h3 class="result-title">{html.escape(title)}</h3>
            <div class="result-subtitle">{html.escape(artists)}</div>
          </div>
          <div>
            <span class="rank-badge">#{rank}</span>
          </div>
        </div>
        <div class="meta-grid">
          {''.join(item for item in metadata if item)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if score_bits:
        st.caption(" · ".join(score_bits))

    description = sheet.description or sheet.scene
    if description:
        visible_description = display_text(description, display_language)
        st.markdown(
            f'<div class="body-copy">{html.escape(visible_description)}</div>',
            unsafe_allow_html=True,
        )

    tabs = st.tabs(["Detalles", "Partitura", "Escuchar", "ABC", "YouTube"])
    with tabs[0]:
        if sheet.analysis:
            st.markdown("**Análisis**")
            st.write(display_text(sheet.analysis, display_language))
        if sheet.difficulty_explanation:
            st.markdown("**Dificultad**")
            st.write(display_text(sheet.difficulty_explanation, display_language))
        if sheet.complexity_signals:
            st.markdown("**Señales de complejidad**")
            st.write(display_text(", ".join(sheet.complexity_signals), display_language))

    with tabs[1]:
        pdf_path = resolve_score_pdf(sheet)
        page_paths = resolve_score_pages(sheet)

        if page_paths:
            for page_number, page_path in enumerate(page_paths, start=1):
                st.image(
                    str(page_path),
                    caption=f"Pagina {page_number}",
                    use_container_width=True,
                )
        else:
            st.info("No hay partitura renderizada disponible para este resultado.")

        if pdf_path is not None:
            st.download_button(
                "Descargar PDF",
                data=pdf_path.read_bytes(),
                file_name=safe_download_name(title, ".pdf"),
                mime="application/pdf",
                key=f"download-pdf-{rank}-{result.document_id}",
            )

    with tabs[2]:
        if sheet.leadsheet:
            render_abc_player(sheet.leadsheet, f"{rank}-{result.document_id}")
        else:
            st.info("Este resultado no trae ABC/leadsheet para generar audio.")

    with tabs[3]:
        if sheet.leadsheet:
            st.code(sheet.leadsheet, language="text")
            st.download_button(
                "Descargar ABC",
                data=sheet.leadsheet,
                file_name=safe_download_name(title, ".abc"),
                mime="text/plain",
                key=f"download-abc-{rank}-{result.document_id}",
            )
        else:
            st.info("Este resultado no trae ABC/leadsheet en el indice.")

    with tabs[4]:
        youtube_url = youtube_watch_url(sheet.youtube_id)
        if youtube_url:
            st.video(youtube_url)
            st.link_button("Abrir en YouTube", youtube_url)
        else:
            st.info("Este resultado no trae enlace de YouTube.")

    st.markdown("</div>", unsafe_allow_html=True)


def run_search(
    *,
    repository: ElasticsearchSheetMusicRepository,
    query_text: str,
    filters: SearchFilters | None,
    use_lexical: bool,
    use_semantic: bool,
    use_dense: bool,
    use_music_dense: bool,
    use_reranker: bool,
    retrieval_size: int,
    results_to_show: int,
) -> list[RetrievedSheetMusic]:
    modes = build_modes(use_lexical=use_lexical, use_semantic=use_semantic)
    dense_configs: tuple[DenseConfig, ...] = ()
    if use_dense:
        dense_configs = (
            DenseConfig(
                name="text_dense",
                vector_field=VECTOR_FIELD,
                embedder=init_dense_embedder(),
            ),
        )

    if use_music_dense:
        dense_configs += (
            DenseConfig(
                name="music_dense",
                vector_field=MUSIC_VECTOR_FIELD,
                embedder=init_music_embedder(),
            ),
        )

    if not modes and not dense_configs:
        raise ValueError("Activa al menos una estrategia de busqueda.")

    query = Query(value=query_text)
    retrieved = repository.search(
        query=query,
        size=retrieval_size,
        modes=modes,
        dense_configs=dense_configs,
        filters=filters,
        k=retrieval_size,
        num_candidates=max(100, retrieval_size),
        rank_window_size=50,
    )

    if not use_reranker:
        return retrieved[:results_to_show]

    try:
        reranker = init_reranker()
        return reranker.rerank(query=query, candidates=retrieved, top_k=results_to_show)
    except Exception as exc:
        st.warning(
            "El reranker no se pudo cargar. Muestro los resultados recuperados sin reordenarlos. "
            f"Detalle: {exc}"
        )
        return retrieved[:results_to_show]


def generate_rag_answer(query_text: str, results: list[RetrievedSheetMusic]) -> str:
    answer = init_response_generator().generate(
        query=Query(value=query_text),
        context=Context(documents=results),
    )
    return answer.text


def render_sidebar() -> dict[str, object]:
    st.sidebar.markdown("### Ajustes")
    index_name = st.sidebar.text_input("Indice Elasticsearch", value=DEFAULT_INDEX_NAME)

    st.sidebar.markdown("### Estrategias")
    use_lexical = st.sidebar.toggle("Lexical", value=True)
    use_semantic = st.sidebar.toggle("Semantic", value=True)
    use_dense = st.sidebar.toggle("Text dense", value=True)
    music_dense_available = is_clamp3_available(os.getenv("CLAMP3_ROOT"))
    music_dense_help = (
        "Usa CLaMP3. Puede tardar bastante al cargarse."
        if music_dense_available
        else "Requiere una instalación externa de CLaMP3 configurada mediante CLAMP3_ROOT."
    )
    use_music_dense = st.sidebar.toggle(
        "Music dense",
        value=False,
        help=music_dense_help,
        disabled=not music_dense_available,
    )
    if not music_dense_available:
        st.sidebar.caption("CLaMP3 no está configurado en este entorno.")
    use_query_rewriter = st.sidebar.toggle("Query rewriter", value=False)
    use_filters = st.sidebar.toggle("Filtros estructurados", value=True)
    use_reranker = st.sidebar.toggle("Reranking", value=False)
    generate_answer = st.sidebar.toggle("Respuesta RAG", value=True)

    st.sidebar.markdown("### Resultados")
    retrieval_size = st.sidebar.slider("Candidatos", 5, 50, 20, step=5)
    results_to_show = st.sidebar.slider("Visibles", 3, 15, 6)

    st.sidebar.markdown("### Diagnostico")
    show_debug_filters = st.sidebar.checkbox("Mostrar filtros", value=False)
    show_debug_scores = st.sidebar.checkbox("Mostrar scores", value=False)

    return {
        "index_name": index_name.strip(),
        "use_lexical": use_lexical,
        "use_semantic": use_semantic,
        "use_dense": use_dense,
        "use_music_dense": use_music_dense,
        "use_query_rewriter": use_query_rewriter,
        "use_filters": use_filters,
        "use_reranker": use_reranker,
        "generate_answer": generate_answer,
        "retrieval_size": retrieval_size,
        "results_to_show": results_to_show,
        "show_debug_filters": show_debug_filters,
        "show_debug_scores": show_debug_scores,
    }


def render_status(index_name: str, count: int | None, config: dict[str, object]) -> None:
    active = []
    if config["use_lexical"]:
        active.append("Lexical")
    if config["use_semantic"]:
        active.append("Semantic")
    if config["use_dense"]:
        active.append("Text dense")
    if config["use_music_dense"]:
        active.append("Music dense")
    if config["use_query_rewriter"]:
        active.append("Query rewrite")
    if config["use_filters"]:
        active.append("Filters")
    if config["use_reranker"]:
        active.append("Reranker")

    count_label = f"{count} partituras" if count is not None else "indice conectado"
    pills = [
        f'<span class="status-pill">{html.escape(index_name)}</span>',
        f'<span class="status-pill">{html.escape(count_label)}</span>',
        f'<span class="status-pill">{html.escape(" + ".join(active) or "sin estrategias")}</span>',
    ]
    st.markdown(
        '<div class="status-row">' + "".join(pills) + "</div>",
        unsafe_allow_html=True,
    )


def main() -> None:
    inject_styles()

    render_hero()

    config = render_sidebar()
    index_name = str(config["index_name"])
    if not index_name:
        st.error("Indica el nombre del indice de Elasticsearch.")
        st.stop()

    try:
        repository = init_repository(index_name)
    except Exception as exc:
        st.error("No he podido conectar con Elasticsearch.")
        st.exception(exc)
        st.stop()

    count = get_index_count(repository, index_name)
    render_status(index_name=index_name, count=count, config=config)

    examples = [
        "Recommend an upbeat and easy piece to play at a family party",
        "Find an intermediate jazz tune in 4/4 with triplets",
        "Quiero una pieza en do menor con muchas alteraciones",
        "Recommend a romantic jazz standard for a rainy cafe scene",
    ]

    st.markdown('<div class="section-title">¿Qué quieres buscar?</div>', unsafe_allow_html=True)
    selected_example = st.selectbox(
        "Ejemplos rapidos",
        examples,
        index=0,
        help="Puedes elegir un ejemplo y modificarlo en la caja de consulta.",
    )
    query_text = st.text_area(
        "Consulta",
        value=selected_example,
        height=112,
        help="Escribe aquí la petición en lenguaje natural.",
    )
    submitted = st.button("Buscar", type="primary", use_container_width=True)

    if not submitted:
        st.info("Escribe una consulta o elige un ejemplo rapido para empezar.")
        st.stop()

    if not query_text.strip():
        st.warning("Escribe una consulta antes de buscar.")
        st.stop()

    query = Query(value=query_text.strip())
    retrieval_query = query
    if bool(config["use_query_rewriter"]):
        with st.spinner("Reescribiendo consulta para recuperación..."):
            retrieval_query = rewrite_query_for_retrieval(
                query,
                show_debug=bool(config["show_debug_filters"]),
            )

    filters: SearchFilters | None = None
    if bool(config["use_filters"]):
        with st.spinner("Extrayendo filtros de la consulta..."):
            filters = extract_filters(query, show_debug=bool(config["show_debug_filters"]))

    try:
        with st.spinner("Recuperando partituras..."):
            results = run_search(
                repository=repository,
                query_text=retrieval_query.value,
                filters=filters,
                use_lexical=bool(config["use_lexical"]),
                use_semantic=bool(config["use_semantic"]),
                use_dense=bool(config["use_dense"]),
                use_music_dense=bool(config["use_music_dense"]),
                use_reranker=bool(config["use_reranker"]),
                retrieval_size=int(config["retrieval_size"]),
                results_to_show=int(config["results_to_show"]),
            )
    except Exception as exc:
        st.error("La busqueda ha fallado.")
        st.exception(exc)
        st.stop()

    if bool(config["show_debug_filters"]) and filters is not None:
        with st.expander("Filtros detectados"):
            st.json(filters.model_dump(exclude_none=True))

    if not results:
        st.warning("No se encontraron resultados con esa configuracion.")
        st.stop()

    if bool(config["generate_answer"]):
        with st.spinner("Generando respuesta RAG..."):
            try:
                answer_text = generate_rag_answer(query.value, results)
            except Exception as exc:
                st.warning(f"No se pudo generar respuesta RAG: {exc}")
            else:
                st.markdown(
                    f"""
                    <div class="answer-box">
                      <h3>Recomendacion</h3>
                      <div class="body-copy">{html.escape(answer_text)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown(
        f'<div class="section-title">Resultados recuperados ({len(results)})</div>',
        unsafe_allow_html=True,
    )
    display_language = detect_display_language(query.value)
    for index, result in enumerate(results, start=1):
        render_result(
            result,
            index,
            show_scores=bool(config["show_debug_scores"]),
            display_language=display_language,
        )


if __name__ == "__main__":
    main()
