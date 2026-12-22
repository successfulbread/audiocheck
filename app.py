"""AudioCheQ v3.8.4 BETA - upload-only interface; extended spectral persistence evidence."""
from __future__ import annotations

import html
from pathlib import Path
import re
import tempfile
import logging
import gc

import streamlit as st

APP_VERSION = "3.8.4 BETA"
REQUIRED_ENGINE_VERSION = APP_VERSION
st.set_page_config(page_title="AudioCheQ | Audio Source, Recording Origin & Spectrogram Analyzer", page_icon=":material/graphic_eq:", layout="wide", initial_sidebar_state="collapsed")

# Load this release's uniquely named engine from the SAME directory as app.py.
# This avoids a stale analyzer.py left in GitHub or an unrelated `analyzer`
# module elsewhere on the Python import path. There is no fallback to an old
# analyzer, because it would silently undo the fixed NDR detection.
import importlib.util
ENGINE_PATH = Path(__file__).resolve().with_name("audiocheq_engine_v270.py")
if not ENGINE_PATH.is_file():
    st.error(f"AudioCheQ v{APP_VERSION} is missing its audio engine file.")
    st.write("Missing: **audiocheq_engine_v270.py** beside **app.py**.")
    st.info(f"Upload the matching files from the v{APP_VERSION} update into the GitHub repository root, then reboot your Streamlit app. Do not upload the ZIP itself.")
    st.stop()
try:
    _spec = importlib.util.spec_from_file_location("audiocheq_engine_v270", ENGINE_PATH)
    if not _spec or not _spec.loader:
        raise ImportError("Cannot load engine from the local Python file")
    _engine = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_engine)
except Exception as exc:
    st.error(f"AudioCheQ could not load its v{REQUIRED_ENGINE_VERSION} audio engine.")
    st.code(f"{type(exc).__name__}: {exc}", language="text")
    st.write(f"Engine file: `{ENGINE_PATH.name}`")
    st.info("Check that the complete ZIP contents are in the repository root and that Streamlit has finished installing packages.txt and requirements.txt.")
    st.stop()

_analyzer_loaded = getattr(_engine, "ANALYZER_VERSION", "missing")
_required_exports = ("MAX_BYTES", "analyze", "analyze_path", "ANALYZER_VERSION")
_missing_exports = [name for name in _required_exports if not hasattr(_engine, name)]
if _analyzer_loaded != REQUIRED_ENGINE_VERSION or _missing_exports:
    st.error("The website requires a different audio engine version.")
    st.write(f"Website: **{APP_VERSION}**; required engine: **{REQUIRED_ENGINE_VERSION}**; loaded engine: **{_analyzer_loaded}**.")
    if _missing_exports:
        st.write("Missing engine fields: " + ", ".join(_missing_exports))
    st.write(f"Loaded engine file: `{ENGINE_PATH.name}`")
    st.info(f"Install the complete v{APP_VERSION} package if your v{REQUIRED_ENGINE_VERSION} engine is missing or outdated, then reboot the app.")
    st.stop()

MAX_BYTES = _engine.MAX_BYTES
ANALYZER_VERSION = _engine.ANALYZER_VERSION
LOGGER = logging.getLogger("audiocheq")
analyze = _engine.analyze
analyze_path = _engine.analyze_path
from upload_runtime import analysis_slot, AnalysisBusy, log_memory
from mobile_upload import mobile_picker, write_mobile_upload
from report_store import ReportConfig, local_reports, ReportError, new_snapshot

st.markdown("""
<style>
html, body, .stApp{font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;}
.block-container{max-width:1280px;padding-top:1.1rem;padding-bottom:3rem;}
.ac-hero{position:relative;overflow:hidden;border:1px solid #B7C5CF;border-radius:24px;padding:26px 29px;margin:0 0 20px;}
.ac-brand{position:relative;z-index:1;font-size:clamp(2.3rem,6vw,3.4rem);line-height:1.09;letter-spacing:-.05em;font-weight:900;margin:0 0 8px;}
.ac-intro{position:relative;z-index:1;max-width:610px;font-size:1rem;margin:0;line-height:1.5;}
.ac-hero-mark{position:absolute;right:16px;top:12px;width:360px;height:150px;opacity:.95;pointer-events:none;}
.ac-tagline{position:relative;z-index:1;font-size:1.03rem;font-weight:850;letter-spacing:.05em;text-transform:uppercase;margin:0 0 7px;}
.ac-heading{font-size:1.37rem;font-weight:850;margin:18px 0 12px;}
.ac-meta{font-size:.82rem;margin:-3px 0 15px;overflow-wrap:anywhere;}
.ac-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px;margin-bottom:17px;}
.ac-card{border:1.7px solid;border-radius:19px;padding:16px 17px 13px;min-width:0;}
.ac-top{display:flex;align-items:center;gap:7px;margin-bottom:11px;}
.ac-icon{font-size:1.15rem;line-height:1.2;flex:none;}
.ac-label{font-size:.85rem;font-weight:800;flex:1;}
.ac-pill{border-radius:999px;font-size:.68rem;font-weight:850;padding:5px 9px;white-space:nowrap;}
.ac-sub{font-size:.8rem;font-weight:680;margin-top:8px;}
.ac-result{font-size:1.23rem;line-height:1.3;font-weight:850;overflow-wrap:anywhere;min-height:1.4em;}
.ac-card.none .ac-result{font-size:1.03rem;}
.ac-card details{border-top:1px solid #B7C5CF;margin-top:13px;padding-top:10px;overflow:hidden;}
.ac-card summary{font-size:.9rem;font-weight:800;cursor:pointer;}
.ac-card details p,.ac-card details li{font-size:.9rem;line-height:1.57;}
.ac-card details p{margin:10px 0 4px;}
.ac-card details ul{margin:9px 0 0;padding-left:20px;}
.ac-card details li{margin:6px 0;}
.ac-card.ac-feature{grid-column:1 / -1;}
.ac-grid{align-items:start;}
.ac-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:13px 0;padding:10px;border-radius:10px;}
.ac-metric{display:flex;flex-direction:column;font-size:.75rem;line-height:1.34;gap:3px;}
.ac-metric strong{font-size:.84rem;}
.ac-observation-title{font-weight:850;font-size:.85rem;margin:7px 0 8px;}
.ac-interpret-label{font-size:.80rem;font-weight:820;margin-top:13px;}
.ac-observations{border:1px solid #B7C5CF;border-radius:11px;padding:10px 12px 10px 30px !important;margin:8px 0 13px !important;}
.ac-observations li{font-size:.82rem !important;margin:5px 0 !important;line-height:1.48 !important;}
.ac-evidence-intro{margin-top:14px;margin-bottom:8px;font-weight:850;font-size:.85rem;}
.ac-evidence{margin:10px 0 15px;padding:9px;border:1px solid #B7C5CF;border-radius:13px;}
.ac-evidence img{width:100%;height:auto;display:block;border-radius:8px;}
.ac-evidence figcaption{font-size:.8rem;margin:9px 2px 0;line-height:1.48;}
.ac-card details.ac-raw{border-top:1px dashed #B7C5CF;margin-top:13px;padding-top:9px;}
.ac-card details.ac-raw summary{font-size:.79rem;font-weight:700;}
.ac-card details.ac-raw li{font-size:.79rem;line-height:1.5;}
.ac-card .ac-interpret-label{margin-bottom:5px;}
.ac-foot{font-size:.78rem;margin-top:16px;}
.stTabs [data-baseweb="tab"]{font-weight:800 !important;}
[data-testid="stFileUploader"]{border:2px solid #B7C5CF !important;border-radius:16px;padding:13px 14px 7px;}
[data-testid="stFileUploader"] section{border:1.5px dashed #B7C5CF !important;}
[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] [data-testid="baseButton-secondary"]{border:2px solid #B7C5CF !important;font-weight:900 !important;min-height:46px;}
[data-testid="stButton"] button[kind="primary"],
[data-testid="stBaseButton-primary"]{border:2px solid #B7C5CF !important;font-weight:900 !important;min-height:53px !important;border-radius:12px !important;}
[data-testid="stFormSubmitButton"] button{border:2px solid #B7C5CF !important;font-weight:900 !important;min-height:46px !important;}
.ac-step{font-size:.99rem;font-weight:850;margin:9px 0 9px;}
.ac-file-ready{border:1px solid #B7C5CF;border-radius:12px;padding:11px 14px;font-weight:750;margin:11px 0 13px;overflow-wrap:anywhere;}
.ac-file-waiting{font-size:.85rem;margin:11px 0 13px;}
@media(max-width:1020px){.ac-grid{grid-template-columns:1fr;gap:11px;}
.ac-hero{padding:21px 18px;}
.ac-hero-mark{width:150px;right:2px;top:8px;opacity:.28;}
.block-container{padding-top:.55rem;}
.ac-card{padding:14px 15px 12px;}
.ac-top{margin-bottom:8px;}}
.ac-build{position:relative;z-index:1;font-size:.74rem;font-weight:750;margin-top:12px;letter-spacing:.02em;}
.ac-choices{display:flex;flex-wrap:wrap;gap:6px;margin:5px 0 11px;}
.ac-choice{font-size:.75rem;font-weight:760;border:1px solid transparent;border-radius:9px;padding:7px 10px;line-height:1.2;white-space:normal;}
.ac-quick{display:flex;gap:7px;flex-wrap:wrap;margin-top:10px;}
.ac-quick-one{padding:7px 10px;border:1px solid #B7C5CF;border-radius:10px;display:flex;flex-direction:column;gap:2px;min-width:106px;max-width:100%;}
.ac-quick-one span{font-size:.68rem;font-weight:720;}
.ac-quick-one strong{font-size:.94rem;font-weight:850;overflow-wrap:anywhere;}
.ac-card details p{margin:12px 0 7px;line-height:1.63;font-size:.91rem;}
.ac-analysis-build{font-size:.78rem;margin:-9px 0 12px;}
.ac-warning-note{padding:10px 13px;border-radius:12px;margin-bottom:12px;font-size:.87rem;font-weight:650;}
.ac-measure-head{font-weight:850;font-size:.82rem;margin:15px 0 7px;}
.ac-measure-list{padding-left:20px !important;margin:0 0 10px !important;}
.ac-measure-list li{font-size:.80rem !important;line-height:1.52 !important;overflow-wrap:anywhere;}
.ac-tag-fields{max-height:360px;overflow:auto;display:grid;gap:5px;border:1px solid #B7C5CF;border-radius:12px;padding:9px;}
.ac-tag-field{display:grid;grid-template-columns:minmax(70px,115px) minmax(0,1fr);gap:4px 8px;padding:6px 5px;border-bottom:1px solid #B7C5CF;font-size:.78rem;overflow-wrap:anywhere;}
.ac-tag-field small{grid-column:2;}
.ac-source-scores{font-size:.79rem;line-height:1.5;margin:11px 0;}
.ac-score-key,.ac-score-label,.ac-score-values{display:flex;justify-content:space-between;gap:8px;}
.ac-score-key{font-size:.72rem;margin:6px 0;}
.ac-score-minus{color:#B64F53}.ac-score-plus{color:#25815F}
.ac-score-row{margin:6px 0}.ac-score-row svg{display:block;width:100%;height:14px;}
.ac-score-values{font-size:.69rem;line-height:1.2;font-variant-numeric:tabular-nums;}
.ac-score-label strong{font-variant-numeric:tabular-nums;}
.ac-card.ac-feature{padding:19px 21px;}
.ac-origin-summary{margin-top:10px;padding:11px 13px;border-radius:12px;border:1px solid #B7C5CF;line-height:1.5;font-size:.85rem;}
.ac-confidence{display:inline-flex;gap:6px;align-items:baseline;font-weight:850;font-size:1.45rem;margin:6px 0 4px;}
.ac-confidence small{font-size:.73rem;font-weight:700;}
.ac-source-alternatives{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;font-size:.76rem;}
.ac-source-alternatives span{padding:6px 9px;border-radius:8px;border:1px solid #B7C5CF;}
@media(max-width:1020px) {.ac-card.ac-feature{grid-column:1;}}
@media(min-width:1021px) {.ac-card.ac-feature .ac-result{font-size:1.44rem;}}
.ac-data-section{margin:16px 0;padding-top:5px;border-top:1px solid #B7C5CF;}
.ac-origin-group{margin:24px 0 18px;}
.ac-origin-group-title{font-size:1.03rem;font-weight:850;margin:0 0 9px;padding:8px 0 7px;border-bottom:2px solid #B7C5CF;}
.ac-card.ac-origin.none details .ac-measure-head,.ac-card.ac-origin.none details .ac-origin-group-title,.ac-card.ac-origin.none details > summary{border-radius:5px;padding:6px 8px;}
.ac-applied-weight{font-variant-numeric:tabular-nums;}
.ac-card details .ac-origin-positive,.ac-card details .ac-origin-negative,.ac-card details .ac-origin-nil{padding:10px 12px;border-radius:9px;border:1px solid #B7C5CF;}
.ac-card details .ac-origin-positive{border-left:4px solid #B7C5CF;}
.ac-card details .ac-origin-negative{border-left:4px solid #B7C5CF;}
.ac-card details .ac-origin-nil{border-left:4px solid #B7C5CF;}
.ac-origin-nil-group{margin:20px 0;padding:10px 12px;border:1px solid #B7C5CF;border-radius:9px;}
.ac-origin-nil-group>summary{font-weight:800;cursor:pointer;}
.ac-origin-test-group{font-size:.78rem;font-weight:700;margin-top:16px;}
.ac-card details.ac-origin-evidence-group{border:1px solid var(--ac-line,#B7C5CF);border-radius:10px;padding:11px 13px;margin:9px 0;}
.ac-card details.ac-origin-test{border-top:1px solid var(--ac-line,#B7C5CF);margin-top:9px;padding:9px 0 0;}
.ac-card details.ac-origin-test>summary{font-size:.84rem;font-weight:700;overflow-wrap:anywhere;}
.ac-card details.ac-origin-evidence-group>summary{overflow-wrap:anywhere;}
.ac-spectrum-interpretation{overflow-wrap:anywhere;}

.ac-origin-score{font-size:.88rem;font-weight:800;margin:6px 0 9px;font-variant-numeric:tabular-nums;}
.ac-data-scroll{overflow:auto;max-height:310px;margin:9px 0 12px;border:1px solid #B7C5CF;border-radius:8px;}
.ac-data-table{border-collapse:collapse;width:100%;font-size:.78rem;line-height:1.4;}
.ac-data-table th,.ac-data-table td{padding:7px 9px;text-align:left;vertical-align:top;border-bottom:1px solid #B7C5CF;min-width:75px;}
.ac-data-table th{position:sticky;top:0;font-weight:800;z-index:1;}
.ac-card .ac-data-section p{font-size:.86rem;line-height:1.5;}
.ac-card details .ac-click-list{max-height:115px;overflow:auto;padding:8px 10px;border:1px solid #B7C5CF;border-radius:7px;font-size:.78rem;line-height:1.6;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;}
.ac-click-measurements .ac-data-section{margin:8px 0;}
.ac-texture-row{display:grid;grid-template-columns:60px minmax(0,1fr) 84px;gap:8px;align-items:center;font-size:.75rem;}
.ac-texture-axis>div{display:flex;justify-content:space-between;gap:4px;font-size:.68rem;align-items:end;text-align:center;}
.ac-texture-row .ac-rpm-track{height:30px;}
.ac-texture-row .ac-rpm-track:before,.ac-texture-row .ac-rpm-dot{top:15px;}
.ac-texture-row .ac-rpm-tick{top:1px;height:28px;}
.ac-rotation-reading{border-top:1px solid #B7C5CF;padding:8px 0;}
.ac-rotation-bar{display:grid;grid-template-columns:minmax(90px,1.5fr) minmax(40px,1fr) 36px;gap:6px;align-items:center;font-size:.72rem;margin:4px 0;}
.ac-rotation-bar-track{height:8px;background:#e5eaf0;border-radius:4px;overflow:hidden;}
.ac-rotation-bar-track i{display:block;height:100%;background:#1265bf;border-radius:4px;}
.ac-rpm-plot{border:1px solid #B7C5CF;border-radius:10px;padding:12px;margin:10px 0;font-size:.78rem;line-height:1.45;}
.ac-timing-gauge{display:flex;align-items:center;gap:16px;flex-wrap:wrap;border:1px solid var(--ac-line);border-radius:12px;padding:13px;margin:12px 0;background:#202C3C;}
.ac-timing-ring{flex:0 0 126px;width:126px;margin:0 auto;}
.ac-timing-ring svg{display:block;width:100%;height:auto;}
.ac-timing-copy{flex:1 1 160px;min-width:0;font-size:.8rem;line-height:1.45;}
.ac-timing-copy strong{font-size:.94rem;}
.ac-timing-copy p{margin:5px 0;}
.ac-timing-copy .ac-timing-warning{border-left:3px solid #FFC45A;padding-left:8px;margin-top:8px;}
.ac-rpm-title{font-size:.9rem;font-weight:800;margin-bottom:5px;}
.ac-rpm-description{font-size:.77rem;margin:7px 0;}
.ac-rpm-legend{display:flex;gap:14px;flex-wrap:wrap;margin:10px 0;}
.ac-rpm-legend span{display:inline-flex;align-items:center;gap:5px;}
.ac-rpm-key-dot{display:inline-block;background:#1265bf;border-radius:50%;width:10px;height:10px;}
.ac-rpm-key-tick{display:inline-block;border-left:2px dashed #7a8591;height:16px;}
.ac-rpm-scroll{overflow-x:auto;max-width:100%;padding-bottom:6px;}
.ac-rpm-sequence{display:flex;width:max-content;min-width:100%;}
.ac-rpm-turn{flex:1 0 104px;text-align:center;font-variant-numeric:tabular-nums;}
.ac-rpm-turn-label{font-size:.72rem;font-weight:700;}
.ac-rpm-track{position:relative;height:38px;box-sizing:border-box;}
.ac-rpm-track:before{content:"";position:absolute;top:19px;left:0;right:0;border-top:1px solid #a9b6c1;}
.ac-rpm-tick{position:absolute;top:4px;height:30px;left:50%;border-left:2px dashed #B7C5CF;}
.ac-rpm-dot{position:absolute;top:19px;transform:translate(-50%,-50%);height:11px;width:11px;border-radius:50%;background:#1265bf;border:1px solid white;box-shadow:0 0 0 1px #1265bf;}
.ac-rpm-found{font-weight:800;font-size:.75rem;}
.ac-rpm-expected,.ac-rpm-offset{font-size:.72rem;}
.ac-rpm-gaps{border-top:1px solid #B7C5CF;padding-top:7px;margin-top:7px;}
.ac-origin-stages{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:9px;margin:10px 0;}
.ac-origin-stage{border:1px solid #B7C5CF;border-radius:10px;padding:12px;overflow-wrap:anywhere;}
.ac-stage-label{font-size:.72rem;font-weight:750;}
.ac-stage-title{display:flex;justify-content:space-between;gap:10px;font-size:1.05rem;font-weight:850;margin:5px 0;}
.ac-stage-title strong{white-space:nowrap;}
.ac-stage-reason{font-size:.82rem;line-height:1.5;}
.ac-rpm-run{border-top:1px solid #B7C5CF;padding:10px 0 8px;}
.ac-rpm-noise-dot{position:absolute;top:19px;transform:translate(-50%,-50%) rotate(45deg);height:10px;width:10px;border:1px solid #B7C5CF;}
.ac-rpm-key-noise{display:inline-block;transform:rotate(45deg);width:9px;height:9px;background:#C46A12;}
.ac-cassette-diagram{max-width:340px;margin:6px auto;}
.ac-cassette-card{border:1px solid #B7C5CF;border-radius:12px;padding:12px;margin:10px 0 2px;}
.ac-cassette-card-title{display:flex;justify-content:space-between;gap:10px;align-items:center;font-size:.87rem;font-weight:850;margin-bottom:8px;}
.ac-cassette-badge{display:inline-block;border:1px solid #B7C5CF;border-radius:999px;padding:3px 8px;font-size:.7rem;font-weight:800;}
.ac-cassette-shell{position:relative;max-width:360px;height:144px;margin:8px auto 12px;background:#EAF0F7;border:2px solid #72859A;border-radius:14px;box-shadow:inset 0 0 0 1px #D9E3ED;}
.ac-cassette-window{position:absolute;left:62px;right:62px;top:28px;height:34px;background:#FDFEFE;border:2px solid #9FB1C1;border-radius:10px;}
.ac-cassette-strip{position:absolute;left:78px;right:78px;top:44px;height:2px;background:#66788D;}
.ac-cassette-reel{position:absolute;top:49px;width:58px;height:58px;border:4px solid #6F8298;border-radius:50%;background:#F8FBFD;box-sizing:border-box;}
.ac-cassette-reel.ac-left{left:60px;}
.ac-cassette-reel.ac-right{right:60px;}
.ac-cassette-reel-core{position:absolute;top:68px;width:20px;height:20px;border:3px solid #6F8298;border-radius:50%;background:#F8FBFD;box-sizing:border-box;}
.ac-cassette-reel-core.ac-left{left:79px;}
.ac-cassette-reel-core.ac-right{right:79px;}
.ac-cassette-head{position:absolute;left:50%;transform:translateX(-50%);top:86px;width:42px;height:18px;border:3px solid #6F8298;border-radius:6px;background:#FDFEFE;box-sizing:border-box;}
.ac-cassette-guide{position:absolute;top:92px;width:16px;height:16px;border:3px solid #6F8298;border-radius:50%;background:#FDFEFE;box-sizing:border-box;}
.ac-cassette-guide.ac-left{left:132px;}
.ac-cassette-guide.ac-right{right:132px;}
.ac-cassette-label{position:absolute;left:0;right:0;text-align:center;font-size:.72rem;font-weight:800;}
.ac-cassette-label.ac-top{top:8px;}
.ac-cassette-label.ac-bottom{bottom:8px;font-size:.7rem;font-weight:700;}
.ac-cassette-spool .ac-cassette-reel{border-color:#C27A14;box-shadow:0 0 0 5px #FFE2A8;background:#FFF9EC;}
.ac-cassette-spool .ac-cassette-reel-core{border-color:#C27A14;background:#FFF9EC;}
.ac-cassette-roller .ac-cassette-guide.ac-right,.ac-cassette-roller .ac-cassette-head{border-color:#C27A14;box-shadow:0 0 0 5px #FFE2A8;background:#FFF9EC;}
.ac-cassette-generic .ac-cassette-head{border-color:#4E708E;box-shadow:0 0 0 4px #D8E9F9;}
.ac-cassette-notes{display:grid;gap:5px;}
.ac-cassette-note{font-size:.78rem;line-height:1.45;}

:root {color-scheme:dark; --ac-ink:#F1F5F9; --ac-muted:#B8C6D6; --ac-page:#101827; --ac-surface:#1B2738; --ac-line:#42556F; --ac-accent:#70B5FF; --ac-teal:#174D40; --ac-blue:#234C76; --ac-amber:#694914; --ac-gray:#343B46;}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stHeader"] {background:var(--ac-page)!important;color:var(--ac-ink)!important;color-scheme:dark;}
.stApp :is(h1,h2,h3,h4,h5,h6,p,label,small,summary,caption,li,th,td,[data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"],[data-testid="stText"],[data-testid="stAlertContentText"]) {color:var(--ac-ink)!important;}
.stApp :is(a,a *) {color:#9BD6FF!important;}
.ac-hero {background:linear-gradient(120deg,#183C65 0%,#38295A 63%,#62471E 100%);border:1px solid #577BA7;border-top:5px solid #7EB7FF;box-shadow:0 4px 16px #00000030;}
.ac-brand,.ac-brand span,.ac-tagline,.ac-intro,.ac-build,.ac-heading,.ac-meta,.ac-step,.ac-analysis-build,.ac-foot,.ac-file-waiting {color:var(--ac-ink)!important;text-shadow:none;}
.ac-hero-mark {opacity:.28!important;}
.ac-hero .ac-brand span {color:#9ED1FF!important;}
.ac-hero .ac-brand {margin:0 0 8px;font-size:clamp(2.3rem,6vw,3.4rem);}
.ac-hero .ac-intro + .ac-intro {margin-top:8px;}
.ac-card,.ac-card * {color:var(--ac-ink)!important;}
.ac-card {background:var(--ac-surface);border:1px solid var(--ac-line);box-shadow:0 2px 8px #00000030;}
.ac-card.strong {background:#153B31;border:1px solid #4FCB99;border-left:6px solid #54DBA9;}
.ac-card.good {background:#193655;border:1px solid #639FDD;border-left:6px solid #70B5FF;}
.ac-card.maybe {background:#493615;border:1px solid #E8B954;border-left:6px solid #FFC45A;}
.ac-card.none {background:var(--ac-gray);border:1px solid #667180;border-left:6px solid #ADB6C2;}
.ac-pill,.ac-choice,.ac-source-alternatives span,.ac-cassette-badge {background:var(--ac-gray);border:1px solid var(--ac-line);}
.ac-card.strong .ac-pill,.ac-choice.ac-chosen {background:var(--ac-teal);border-color:#4BA78D;}
.ac-card.good .ac-pill,.ac-card.good .ac-choice.ac-chosen {background:var(--ac-blue);border-color:#638DB9;}
.ac-card.maybe .ac-pill,.ac-card.maybe .ac-choice.ac-chosen,.ac-cassette-badge {background:var(--ac-amber);border-color:#D3A65C;}
.ac-card.none .ac-pill,.ac-card.none .ac-choice.ac-chosen {background:#414A57;border-color:#687382;}
.ac-choice.ac-muted {background:#303946;opacity:1;}
.ac-metrics,.ac-observations,.ac-quick-one,.ac-origin-summary,.ac-tag-fields,.ac-origin-stage,.ac-cassette-card,.ac-evidence,.ac-rpm-plot,.ac-click-list {background:#202C3C!important;border-color:var(--ac-line)!important;}
.ac-file-ready {background:var(--ac-teal);color:var(--ac-ink);border-color:#4BA78D;}
.ac-warning-note,.ac-origin-negative {background:var(--ac-amber)!important;color:var(--ac-ink)!important;}
.ac-origin-positive {background:var(--ac-teal)!important;}
.ac-origin-nil,.ac-origin-nil-group {background:var(--ac-gray)!important;border-color:#667180!important;}
.ac-data-table {background:var(--ac-surface)!important;color:var(--ac-ink)!important;}
.ac-data-table th {background:#26374B!important;color:var(--ac-ink)!important;}
.ac-card.none .ac-data-table th {background:#414A57!important;}
.ac-data-table tr:nth-child(even) {background:#223044!important;}
.ac-card.none .ac-data-table tr:nth-child(even) {background:#343B46!important;}
.ac-data-table td {border-color:#42556F!important;}
.stApp :is(button,a[role="button"],[role="button"]):not([data-baseweb="tab"]) {background:#29466A!important;color:var(--ac-ink)!important;border-color:#668DBB!important;border-radius:9px;min-height:40px;padding:8px 12px;}
.stApp :is(button,a[role="button"],[role="button"]) :is(p,span,div,small,strong,svg) {color:var(--ac-ink)!important;opacity:1!important;}
.stApp :is([data-testid="stBaseButton-primary"],button[kind="primary"],[data-testid="stFormSubmitButton"] button):not(:disabled):not([aria-disabled="true"]) {background:#205C47!important;border-color:#49C99A!important;}
.stApp :is(button,a[role="button"]):not([data-baseweb="tab"]):hover {background:#3B5E88!important;color:var(--ac-ink)!important;}
.stApp :is(button,a[role="button"]):not([data-baseweb="tab"]):active {background:#345475!important;}
.stApp :is(button:disabled,button[aria-disabled="true"],a[aria-disabled="true"]),.stApp :is(button:disabled,button[aria-disabled="true"],a[aria-disabled="true"]) * {color:#B8C6D6!important;opacity:1!important;}
.stApp :is(button:disabled,button[aria-disabled="true"],a[aria-disabled="true"]):not([data-baseweb="tab"]) {background:#37404C!important;border-color:#65758A!important;}
.stApp :is(button,a,input,textarea,summary):focus-visible {outline:3px solid #70B5FF!important;outline-offset:2px;}
.stTabs [data-baseweb="tab"],.stTabs [data-baseweb="tab"] * {color:var(--ac-ink)!important;background:transparent!important;}
.stTabs [aria-selected="true"] {background:var(--ac-teal)!important;border-bottom:3px solid var(--ac-accent);}
[data-testid="stFileUploader"],[data-testid="stFileUploader"] section {background:var(--ac-surface)!important;border-color:var(--ac-line)!important;}
[data-testid="stFileUploader"] * {color:var(--ac-ink)!important;}
.stApp :is(input,textarea,[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]),[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"],[role="option"] {background:#1B2738!important;color:#F1F5F9!important;}
:is([data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"],[role="option"]) * {color:#F1F5F9!important;}
[role="option"]:hover,[role="option"][aria-selected="true"] {background:#284F4A!important;}
.stApp :is(input,textarea)::placeholder {color:#B8C6D6!important;opacity:1;}
.stApp :is([data-testid="stRadio"],[data-testid="stCheckbox"],[data-testid="stToggle"],[data-testid="stSelectbox"]) :is(label,span,p) {color:var(--ac-ink)!important;}
.stApp :is([data-testid="stExpander"],[data-testid="stAlert"],[data-testid="stPopoverBody"],[data-testid="stTooltipContent"],[data-testid="stSidebar"]) {background:var(--ac-surface)!important;color:var(--ac-ink)!important;}
:is([data-testid="stTooltipContent"],[data-testid="stPopoverBody"],[role="tooltip"]) {background:#1B2738!important;color:#F1F5F9!important;}
:is([data-testid="stTooltipContent"],[data-testid="stPopoverBody"],[role="tooltip"]) * {color:#F1F5F9!important;}
.ac-origin-list {margin:8px 0 0;padding-left:22px;line-height:1.6;font-size:.88rem;}
.ac-origin-list li {padding:3px 0;}
.ac-data-section:has(> .ac-origin-stages){display:none;}

/* Explicit status surfaces and framework controls: light ink on dark fills. */
.ac-status {display:flex;align-items:flex-start;gap:10px;padding:13px 15px;margin:8px 0 12px;border-radius:12px;border:1px solid #48C38E;border-left:5px solid #54DBA9;background:#174A39;color:#D8FFEA!important;font-size:.95rem;font-weight:650;line-height:1.45;}
.ac-status * {color:#D8FFEA!important;}
.ac-status-icon {font-size:1.15rem;line-height:1.2;flex:none;}
.ac-status--info {background:#203C5C;border-color:#709CCB;border-left-color:#70B5FF;color:#D8EBFF!important;}
.ac-status--info * {color:#D8EBFF!important;}
.stApp [data-testid="stAlert"],.stApp [data-testid="stAlert"] [data-baseweb="notification"],.stApp [data-testid="stAlert"] [role="alert"],.stApp [data-baseweb="notification"] {background:#203C5C!important;color:#F1F5F9!important;border-radius:10px;}
.stApp [data-testid="stAlert"] :is(div,p,span,li,svg),.stApp [data-baseweb="notification"] :is(div,p,span,li,svg) {color:#F1F5F9!important;}
.stApp [data-testid="stAlert"] :is([data-testid="stAlertContentWarning"],[data-testid="stAlertContentError"],[data-testid="stAlertContentSuccess"]) {background:transparent!important;}
.stApp [data-testid="stAlert"] [data-baseweb="notification"] > div {background:transparent!important;}
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentError"]),.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) [data-baseweb="notification"] {background:#542739!important;}
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]),.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) [data-baseweb="notification"] {background:#503B15!important;}
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]),.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) [data-baseweb="notification"] {background:#174A39!important;}
.stApp [data-testid="stWidgetLabel"] :is(button,svg),.stApp [data-testid="stHeader"] :is(button,svg),.stApp [data-testid="stToolbar"] :is(button,svg),.stApp [data-testid="stTooltipIcon"] {color:#DCEBFA!important;opacity:1!important;}
.stApp :is([data-testid="stWidgetLabel"],[data-testid="stHeader"],[data-testid="stToolbar"]) svg [fill="currentColor"] {fill:currentColor!important;}
.stApp [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {background:#1B2738!important;border-color:#78A6E0!important;}
.stApp [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child {background:#70B5FF!important;border-color:#70B5FF!important;}
.stApp [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {background:#1B2738!important;}
.stApp [data-testid="stCaptionContainer"] p {color:#C0CDDC!important;}
.stApp [data-testid="stExpander"] summary {background:#24364C!important;color:#F1F5F9!important;}
.stApp :is([data-testid="stCodeBlock"],pre) {background:#202F42!important;color:#F1F5F9!important;}
.stApp :is([data-testid="stCodeBlock"],pre) :is(code,span) {color:#F1F5F9!important;}
@media(max-width:1020px){.ac-hero-mark{display:none;}.ac-hero .ac-intro{max-width:100%;}}

.ac-cassette-shell .ac-cassette-label {color:#17212B!important;}
.stApp [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div {background:#101827!important;}

/* Save/share controls, including Streamlit anchor-based link buttons and nested labels. */
.stApp [data-testid="stExpander"] summary :is(p,span,div,svg),
.stApp [data-testid="stExpander"] [data-testid="stExpanderDetails"],
.stApp [data-testid="stForm"] :is(label,p,span,small,legend) {color:#F1F5F9!important;opacity:1!important;}
.stApp [data-testid="stForm"] {background:#1B2738!important;border-color:#668DBB!important;}
.stApp [data-testid="stExpander"] [data-testid="stCaptionContainer"] p {color:#C0CDDC!important;}
.stApp [data-testid="stLinkButton"] a,.stApp [data-testid="stLinkButton"] a:visited {display:inline-flex;align-items:center;justify-content:center;background:#29466A!important;color:#F1F5F9!important;border:1px solid #83AADD!important;border-radius:9px;padding:9px 14px;min-height:44px;text-decoration:none!important;}
.stApp [data-testid="stLinkButton"] a :is(p,span,div,svg) {color:#F1F5F9!important;opacity:1!important;}
.stApp [data-testid="stLinkButton"] a:hover {background:#3B5E88!important;color:#F1F5F9!important;}
.stApp [data-testid="stFormSubmitButton"] button,.stApp [data-testid="stFormSubmitButton"] button * {color:#F1F5F9!important;opacity:1!important;}
.stApp [data-testid="stForm"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > div:first-child {border-color:#9CC7FF!important;background:#1B2738!important;}
.stApp [data-testid="stForm"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > div:first-child {background:#70B5FF!important;border-color:#70B5FF!important;color:#101827!important;}
.stApp [data-testid="stForm"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) svg {color:#101827!important;fill:#101827!important;}
.ac-upload-error {background:#542739!important;border:2px solid #FF91AC;border-left:7px solid #FF91AC;border-radius:12px;padding:15px 16px;margin:10px 0;color:#FFE1E7!important;overflow-wrap:anywhere;}
.ac-upload-error * {color:#FFE1E7!important;}
.ac-upload-error strong {font-size:1.08rem;display:block;}
.ac-upload-error p {margin:7px 0 0;line-height:1.45;}
.ac-data-table td {overflow-wrap:anywhere;white-space:normal;}
.ac-fingerprint-code {overflow-wrap:anywhere; word-break:break-word; font-family:monospace; font-size:.85rem;}
</style>
""", unsafe_allow_html=True)

st.markdown('''<div class="ac-hero">
<svg class="ac-hero-mark" aria-hidden="true" viewBox="0 0 380 160" xmlns="http://www.w3.org/2000/svg">
 <rect x="5" y="8" width="370" height="144" rx="22" fill="#0F1A2A" fill-opacity=".28" stroke="#7589A3" stroke-opacity=".42"/>
 <g transform="translate(22 25)">
  <rect width="78" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <rect x="9" y="10" width="60" height="28" rx="6" fill="#D8E6F4" opacity=".18"/>
  <circle cx="26" cy="24" r="8" fill="none" stroke="#D8E6F4" stroke-width="2" opacity=".8"/>
  <circle cx="52" cy="24" r="8" fill="none" stroke="#D8E6F4" stroke-width="2" opacity=".8"/>
  <path d="M13 24h8 M57 24h8" stroke="#D8E6F4" stroke-width="2" opacity=".8"/>
 </g>
 <g transform="translate(112 25)">
  <rect width="78" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <circle cx="39" cy="24" r="15" fill="#0F1A2A" stroke="#DCE9F6" stroke-width="2"/>
  <circle cx="39" cy="24" r="4" fill="#DCE9F6"/>
  <path d="M53 12q7 11 0 24" fill="none" stroke="#9ADAD4" stroke-width="2"/>
 </g>
 <g transform="translate(202 25)">
  <rect width="78" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <path d="M10 31 C18 11, 27 41, 35 20 S52 39, 60 17 68 27, 68 27" fill="none" stroke="#F5D98F" stroke-width="2.4" stroke-linecap="round"/>
  <path d="M10 37 H68" stroke="#7893B1" stroke-width="1.5" opacity=".7"/>
 </g>
 <g transform="translate(292 25)">
  <rect width="56" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <path d="M15 32 L15 18 L24 14 L24 28 Z" fill="#DCE9F6" opacity=".82"/>
  <path d="M30 31 Q37 15 43 31" fill="none" stroke="#9ADAD4" stroke-width="2.4"/>
  <path d="M12 38 H44" stroke="#7893B1" stroke-width="1.5" opacity=".7"/>
 </g>
 <g transform="translate(22 87)">
  <rect width="96" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <rect x="12" y="11" width="31" height="25" rx="5" fill="#DCE9F6" opacity=".20"/>
  <rect x="53" y="11" width="31" height="25" rx="5" fill="#DCE9F6" opacity=".12"/>
  <path d="M18 26 h19" stroke="#DCE9F6" stroke-width="2" opacity=".82"/>
  <path d="M58 17 h20 M58 23 h14 M58 29 h17" stroke="#DCE9F6" stroke-width="2" opacity=".55"/>
 </g>
 <g transform="translate(132 87)">
  <rect width="78" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <path d="M13 35 L13 23 L26 17 L39 26 L39 35 Z" fill="#DCE9F6" opacity=".16"/>
  <path d="M47 35 L47 15 L61 21 L61 35 Z" fill="#9ADAD4" opacity=".26"/>
  <path d="M13 35 H61" stroke="#7893B1" stroke-width="1.5" opacity=".7"/>
 </g>
 <g transform="translate(222 87)">
  <rect width="126" height="48" rx="11" fill="#213246" stroke="#7F93AB"/>
  <path d="M12 28 H112" stroke="#7893B1" stroke-width="1.4" opacity=".55"/>
  <path d="M18 33 V23 M31 33 V17 M44 33 V21 M57 33 V14 M70 33 V19 M83 33 V12 M96 33 V24" stroke="#DCE9F6" stroke-width="2" opacity=".8"/>
  <circle cx="106" cy="20" r="5" fill="#F5D98F"/>
 </g>
</svg>
<h1 class="ac-brand">Audio<span>CheQ</span></h1>
<p class="ac-tagline">Audio source &amp; recording origin analyzer</p>
<p class="ac-intro">AudioCheQ is a free online audio analysis and audio forensics tool for identifying possible recording origins: vinyl records, cassette and reel-to-reel tape, AM/FM radio, television and digital audio.</p><p class="ac-intro">Upload a song or recording to examine its spectrogram, frequency response, noise, playback speed, RPM, pitch and tempo. Designed for Lostwave research, music identification and audio restoration; results are evidence-based estimates.</p><div class="ac-build">v3.8.4 BETA &middot; by Successful-Bread</div></div>''', unsafe_allow_html=True)

if "report" not in st.session_state:
    st.session_state.report = None
if "report_error" not in st.session_state:
    st.session_state.report_error = None
if "upload_nonce" not in st.session_state:
    st.session_state.upload_nonce = 0
if "mobile_upload_nonce" not in st.session_state:
    st.session_state.mobile_upload_nonce = 0


def store_report(rows, meta, name, kind):
    # Do not store the uploaded bytes: only the small resulting report.
    st.session_state.report = {"rows": rows, "meta": meta, "name": name, "kind": kind}
    st.session_state.report_error = None
    st.session_state.pop("published_report", None)


def meaningful(item):
    if not isinstance(item, dict):
        return False
    certainty = str(item.get('certainty', 'Unclear'))
    result = str(item.get('result', '')).lower()
    if certainty not in ('Strong', 'High', 'Possible', 'Tentative'):
        return False
    return not any(phrase in result for phrase in (
        'none detected', 'none found', 'not measurable', 'unclear',
        'no reliable', 'no clear', 'no distinctive', 'source uncertain',
        'cannot assess', 'unavailable', 'no confirmed', 'no pilot found',
        'no embedded', 'no broadcast', 'not confirmed', 'not detected',
        'no signal', 'no dropouts', 'no pattern', 'origin undetermined'))


def badge_class(item):
    if not meaningful(item):
        return 'none'
    return {'Strong': 'strong', 'High': 'strong', 'Possible': 'good',
            'Tentative': 'maybe'}.get(str(item.get('certainty', '')), 'none')


LABELS = {
    'Likely audio source': ('Origins', '&#9835;'),
    'NDR-style 10 kHz dip': ('10 kHz broadcast-filter dip', '&#9836;'),
    'Stereo / phase': ('Channels & phase balance', '&#8646;'),
    'Vinyl rotation': ('Mechanical repetition', '&#9673;'),
    'Likely power system': ('Electrical hum', '&#9889;'),
    'Radio / TV signals': ('TV scanning signals', '&#9737;'),
    'FM stereo pilot': ('FM stereo pilot (19 kHz)', '&#9687;'),
    'Pitch / musical tuning': ('Musical pitch / tuning', '&#9839;'),
    'Musical tempo': ('Tempo & rhythmic stability', '&#9835;'),
    'Musical key': ('Estimated musical key', '&#9839;'),
    'Signal quality checks': ('Audio level, silence & bass balance', '&#8766;'),
    'Playback speed': ('Playback speed — best estimate', '&#8635;'),
    'Digital file history': ('Digital file age', '&#128197;'),
    'Embedded metadata': ('Embedded track metadata', '&#128209;'),
    'RDS / RadioText': ('RDS / station text', '&#128225;'),
    'Wow and flutter': ('Wow & flutter — speed instability', '&#8767;'),
    'Spectral fingerprints': ('Recurring tones and dips', '&#8766;'),
    'Broadcast fingerprints': ('Additional broadcast fingerprints', '&#9836;'),
}


def display_result(key, item):
    item = item if isinstance(item, dict) else {}
    raw = str(item.get('result') or 'Unclear')
    metrics = item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
    if key == 'Likely audio source':
        # Legacy stored results retain internal certainty enums.
        if raw.startswith('Possible '):return 'Likely '+raw[len('Possible '):]
        return raw
    if key == 'Analog wear / transport':
        if not meaningful(item):
            return 'No strong analog-wear clue'
        lower = raw.lower()
        if 'record-like' in lower:
            return 'Mostly record-like wear clues'
        if 'tape-like' in lower:
            return 'Mostly tape-like wear clues'
        if 'mixed' in lower:
            return 'Mixed analog clues'
        return raw
    if key == 'NDR-style 10 kHz dip':
        if meaningful(item):
            center = metrics.get('notch_median_hz')
            if item.get('certainty')=='Tentative':
                return f'Tentative dip near {center:,.0f} Hz' if isinstance(center,(int,float)) else 'Tentative 10 kHz dip'
            return f'Dip detected near {center:,.0f} Hz' if isinstance(center, (int, float)) else '10 kHz dip detected'
        if item.get('certainty') == 'Not measurable':
            return 'Cannot assess 10 kHz'
        return 'No confirmed 10 kHz dip'
    if key == 'Stereo / phase':
        phase=str(item.get('phase_result') or '').lower()
        if 'dual mono' in raw:
            return 'Dual mono — nearly identical channels'
        if raw.lower()=='mono':
            return 'Mono — one audio channel'
        if raw.lower()=='stereo':
            if 'polarity' in phase or 'opposite-phase' in phase:
                return 'Stereo — phase reversal suspected'
            precise=item.get('coherent_delay') or {}
            if precise.get('status') in ('stable','varying'):
                return 'Stereo — '+('varying shared-channel delay' if precise['status']=='varying' else 'shared-channel delay measured')
            if not precise and 'delay' in phase:
                return 'Stereo — possible channel delay'
            return 'Stereo — distinct left/right channels'
        return 'Channel format uncertain'
    if key == 'Analog wear / transport' and not meaningful(item):
        return 'No strong analog-wear clue'
    if key == 'Background hiss' and item.get('certainty') == 'Not measurable':
        return 'Not enough quiet audio to measure hiss'
    if key == 'Possible tape dropouts' and not meaningful(item):
        return 'No likely sound dropouts detected'
    if key == 'Vinyl rotation':
        from evidence_ui import rotation_display
        return rotation_display(item)[0]
    if key == 'FM stereo pilot' and meaningful(item) and metrics.get('pilot_tier') == 'unqualified_trace':
        return 'Tentative 19 kHz pilot-like signal'
    if key == 'FM stereo pilot' and not meaningful(item):
        if (item.get('metrics') or {}).get('pilot_tier')=='unqualified_trace':
            return 'No stable pilot confirmed'
        return 'No pilot confirmed' if item.get('certainty') != 'Not measurable' else '19 kHz unavailable'
    return raw


def why(key, item):
    """One readable explanation with measurements that belong to this recording."""
    item = item if isinstance(item, dict) else {}
    m = item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
    raw = str(item.get('result') or '')
    detail = str(item.get('detail') or '')
    positive = meaningful(item)

    def number(name, digits=1):
        v = m.get(name)
        return f'{v:,.{digits}f}' if isinstance(v, (float, int)) and not isinstance(v, bool) else None

    if key == 'NDR-style 10 kHz dip':
        center = number('notch_median_hz', 0) or number('notch_candidate_hz', 0)
        depth = number('notch_depth_db', 2)
        hits = m.get('notch_sections')
        total = m.get('notch_tested_sections')
        counted = (f' in {hits} of {total} sections examined' if isinstance(hits, int) and isinstance(total, int) else '')
        if positive and center and depth:
            return (f'A notch means a narrow band of missing frequencies, rather than an overall loss of treble. '
                    f'Here the notch is centred near {center} Hz (around 10 kHz), with sound {depth} dB weaker than the neighbouring bands{counted}. '
                    'Decibels (dB) describe how much quieter the notch is; the repeated result makes a random musical gap less likely. '
                    'A historical broadcast filter or later copy could leave this signature. '
                    'The exact frequency can move with tape speed, and the notch does not identify NDR by itself.')
        if positive:
            return 'The detector reports a possible 10 kHz gap, but this saved result has no numeric measurements. Re-upload the recording with v2.5 to obtain a measured centre, depth and consistency check. A filter notch alone cannot identify NDR.'
        if center and depth:
            return (f'The strongest candidate was at {center} Hz and {depth} dB below adjacent sound, '
                    'but it was not deep or repeatable enough on both sides to meet the tighter test. '
                    'A smooth loss of treble is not the same as an intentional narrow broadcast notch.')
        return ('This file did not provide enough usable upper-frequency sound to assess a narrow notch '
                'around 10 kHz. A negative result does not prove the original recording lacked that filter.')

    if key == 'Stereo / phase':
        fmt=str(item.get('format_result') or 'Unclear')
        phase=str(item.get('phase_result') or 'Unclear')
        corr=m.get('median_zero_corr', m.get('zero_corr', m.get('stereo_median_corr')))
        delay=m.get('median_delay_ms',m.get('delay_ms'))
        parts=[]
        if isinstance(corr,(float,int)):
            parts.append(f'correlation r={corr:+.3f}: near +1 means similar signals, near 0 means different content, and a strongly negative value can mean opposing polarity')
        if not item.get('coherent_delay') and isinstance(delay,(float,int)):
            parts.append(f'best-fit left/right timing difference {delay:+.3f} ms (under 0.2 ms is very small; channel differences in a stereo mix can affect this estimate)')
        measured=(' Measured: '+', '.join(parts)+'.') if parts else ''
        if m.get('polarity_suspected'):
            comp=m.get('inverted_right_comparison') or {}
            vals=comp.get('band_corr') or {}
            measured+=' A hypothetical inversion of the right channel gives representative band correlations '+', '.join(f'{k} {v:+.3f}' for k,v in vals.items())+'. This is a comparison only; the uploaded audio is unchanged. Opposing polarity can inflate stereo-difference energy and does not necessarily establish a stereo original.'

        if fmt=='Mono':
            return ('This file stores one sound channel. There is no left-versus-right phase to compare.'
                    ' It could still be a mono copy of a stereo original.'+measured)
        if 'dual mono' in fmt.lower():
            return ('This file stores two channels carrying essentially the same sound. That often means a mono signal'
                    ' was copied into a stereo file, not that the original recording was mono.'+measured)
        if 'polarity' in phase.lower() or 'opposite-phase' in phase.lower():
            consequence='Parts of the shared sound have opposite polarity, which can cancel when the recording is played in mono.'
        elif (item.get('coherent_delay') or {}).get('status') in ('stable','varying') or (not item.get('coherent_delay') and 'delay' in phase.lower()):
            consequence='A small offset between channels may reflect a tape-head alignment problem or later stereo processing.'
        else:
            consequence='Different instruments and effects in each channel naturally reduce correlation; that alone is not a phase fault.'
        return ('The two stored channels are different enough to count as stereo. '+consequence+measured+
                ' These measurements describe the file and may result from mixing, microphone placement, processing or tape transfer; they do not identify a particular medium.')

    if key == 'Likely audio source':
        return ('The origin assessment combines separately measured physical and broadcast signatures. '
                'A reliable FM pilot or decoded RDS supports an FM origin. A TV scan line identifies possible equipment interference, not necessarily a TV broadcast. Encoding and frequency edges are assessed separately. '
                'See each measurement, its applied points and the final totals below.')

    if key == 'Analog wear / transport':
        if not item.get('analog_measurements'):
            return detail or 'Analyze again to see the detailed wear and transport measurements.'
        vinyl=number('record_score',2); tape=number('tape_score',2)
        return ('The measured signal characteristics below distinguish possible physical disc wear from magnetic tape and transport defects. '
                f'The actual origin scores are {vinyl} for vinyl and {tape} for tape. '
                'These are weighted evidence points, not probabilities. Individual measurements are shown even when no source conclusion is supported. '
                'All times refer to sampled parts of the uploaded file, not to its original recording date. ')

    if key == 'Vinyl rotation':
        count = m.get('click_events')
        period = number('fitted_rotation_period_s', 3)
        err = number('click_fit_error_ms', 1)
        if positive and count and period:
            return (f'RPM means revolutions per minute. {count} observed clicks fit a shared rotation period of {period} seconds. '
                    'They may occupy several distinct angular positions, skip turns or start at different times.'
                    + (f' The fit varies by about {err} milliseconds (thousandths of a second).' if err else '')
                    + ' A scratch or defect can click once per revolution, but repeated percussion or editing can mimic the same pattern. '+detail)
        return (detail or 'No convincing repeating click pattern matched 33⅓, 45 or 78 RPM.') + ' A quiet record transfer may have no usable rotational clicks; a competing fit may also prevent a unique RPM estimate.'

    if key == 'Disc surface noise':
        if positive:
            return ('Surface crackle means brief, irregular ticks over a broad range of frequencies, including quiet spaces. '
                    + detail + ' These sounds can point to a record or shellac-disc transfer, but noisy tape and damaged digital copies can sometimes sound similar.')
        return ('No convincing irregular record-surface clicks were isolated from the music. '
                'A clean record or later noise-reduced copy can have no audible crackle.')

    if key == 'Background hiss':
        if item.get('certainty') == 'Not measurable':
            return ('The music did not contain enough genuinely quiet passages to isolate the underlying noise. '
                    'This is an unknown result, not a claim that the recording is hiss-free. '
                    'Cymbals or bright instruments can otherwise be mistaken for tape hiss.')
        level=number('quiet_hiss_dbfs',1)
        frames=m.get('quiet_frames')
        pers=number('persistent_percent',0)
        if positive and level:
            return (f'A broad, fairly steady noise was measured during {frames} quieter one-second passages. '
                    f'The measured high-frequency noise floor was around {level} dBFS (decibels below digital full scale); '
                    f'a consistent hiss-like pattern appeared in approximately {pers}% of the checked quiet frames. '
                    'A steadier, flatter noise bed can support an analog tape-copying explanation, especially with dropouts or wow. '
                    'Records, radio and earlier transfers can also contain hiss; it is not a cassette fingerprint on its own.')
        return ('Quieter passages were examined, but they did not contain a steady enough high-frequency '
                'noise floor to distinguish analog hiss from music or digital noise. This does not exclude a tape source.')

    if key == 'Possible tape dropouts':
        if positive:
            return (detail + ' A dropout is a short reduction or loss of recorded sound, sometimes from '
                    'worn tape, damaged magnetic coating or imperfect head contact. '
                    'An edit or digital glitch could also cause the interruption; several separate dropouts are more persuasive.')
        return ('No qualifying sudden losses of sound were found in the sampled passages. '
                'That does not exclude cassette, because well-preserved tapes need not have audible dropouts.')

    if key == 'Audio bandwidth':
        cutoff=number('estimated_cutoff_khz',2); raw_reach=number('raw_reach_khz',2)
        limit=number('nyquist_khz',2); fm_edge=number('fm_edge_khz',2); am_edge=number('am_edge_khz',2)
        k='Frequency response describes how much sound energy remains at different frequencies. '
        if cutoff: k+=f'The estimated filter edge or spectral reach is {cutoff} kHz. '
        if raw_reach: k+=f'Including residual noise, detectable energy extends to around {raw_reach} kHz. '
        if limit: k+=f'The Nyquist limit imposed by the stored sample rate is {limit} kHz. '
        if (m.get('codec_fingerprint') or {}).get('finding'): k+=m['codec_fingerprint']['finding']+' '
        if fm_edge: k+=f'FM-compatible edge: {fm_edge} kHz ({number("fm_edge_drop_db",1)} dB local decline; {m.get("sharp_sections",0)}/{m.get("tested_sections",0)} excerpts). '
        if am_edge: k+=f'AM-compatible edge: {am_edge} kHz ({number("am_edge_drop_db",1)} dB local decline; {m.get("am_sharp_sections",0)}/{m.get("tested_sections",0)} excerpts). '
        if m.get('broad_high_sections') is not None: k+=f'Broadband high-frequency energy above 18 kHz appears in {m["broad_high_sections"]}/{m.get("tested_sections",0)} excerpts. '
        return k+'FM audio filtering typically restricts the programme band near 15 kHz, although the exact transition varies. Mono audio with a substantially narrower measured response is compatible with AM. Tape and digital processing can imitate either filter; sample-rate limits are not broadcast evidence.'

    if key == 'Likely power system':
        observed = detail if positive and detail else ('No reliable 50 or 60 Hz pattern was confirmed in this recording.')
        countries_50=('50 Hz examples: Germany, France, United Kingdom, Ireland, Spain, Italy, Portugal, '
            'Netherlands, Belgium, Switzerland, Austria, Poland, Sweden, Norway, Finland, Russia, '
            'Ukraine, China, India, Pakistan, Australia, New Zealand, South Africa, Egypt, '
            'Argentina, Chile and Vietnam.')
        countries_60=('60 Hz examples: United States, Canada, Mexico, Brazil, Colombia, Venezuela, Peru, '
            'Ecuador, Costa Rica, Guatemala, Panama, Dominican Republic, South Korea, Taiwan and the Philippines.')
        exception=('Japan uses 50 Hz in the east (including Tokyo) and 60 Hz in the west (including Osaka). '
                   'Some territories or facilities have exceptions. This identifies electrical interference somewhere '
                   'in the recording or copying chain, not the nationality of the artist.')
        return (observed+' Electrical hum from mains electricity may occur at 50 or 60 Hz, often with harmonics at 100 or 120 Hz. It may have entered during copying or digitization. '
                +countries_50+' '+countries_60+' '+exception)

    if key == 'Radio / TV signals':
        if positive and detail:
            return detail + ' The known reference frequencies are 15,734.26 Hz (NTSC) and 15,625 Hz (PAL/SECAM). A stable scanning tone could have entered during a later transfer; it is not proof the music came from television.'
        return 'No stable narrow peak near 15,734.26 Hz (NTSC) or 15,625 Hz (PAL/SECAM) was confirmed. Lossy encoding or a limited frequency range can erase these clues.'

    if key == 'FM stereo pilot':
        if m.get('pilot_tier') in ('residual','unqualified_trace','persistent_faint_trace'):
            return detail
        hz = number('measured_hz', 1)
        prominence = number('prominence_db', 1)
        sections = m.get('strong_sections', m.get('pilot_hits'))
        if positive and hz:
            return (f'A narrow signal was measured at {hz} Hz, near the 19,000 Hz FM stereo pilot.'
                    + (f' It rises {prominence} dB above nearby sound.' if prominence else '')
                    + (f' {sections} sampled sections passed the strongest checks.' if isinstance(sections,int) else '')
                    + ' A pilot is a normally inaudible 19 kHz guide tone that helps FM stereo receivers rebuild the 38 kHz stereo-difference signal. Its prominence in dB measures how far it rises above nearby frequencies, not how loud it sounds. An electronic tone can mimic it, so a reliable pilot receives substantial weight in the origin assessment especially when a compatible treble cutoff is also measured.')
        return 'The FM stereo pilot is a narrow, normally inaudible 19,000 Hz guide tone. No sufficiently stable line was found. Tuners commonly remove it, so its absence does not rule out an earlier FM broadcast; the separate audio-cutoff test can still support FM when the pilot is absent.'

    if key == 'Wow and flutter' and 'unreliable' in raw.lower():
        rejected=number('rejected_rms_cents',1)
        return (f'A possible tone shifted by {rejected} cents RMS, far too much to trust as normal mechanical wow. '
                if rejected else 'The reference-tone pitch track was unreliable. ')+(
                'The analyzer rejects this candidate rather than confusing a musical note or wrong harmonic '
                'with tape speed variation. No usable wow/flutter conclusion can be drawn.')
    if key == 'Wow and flutter' and m.get('reference_type')=='musical_harmonics':
        return detail
    if key == 'Wow and flutter':
        rms = number('rms_cents', 2)
        rate = number('rate_hz', 2)
        if positive and rms and rate:
            return (f'A trackable reference tone varies by about {rms} cents RMS at a recurring rate of {rate} cycles per second. '
                    'A cent is one hundredth of a musical semitone; RMS is the typical size of that variation. '
                    'The rate in Hz is how often it repeats each second. Slow wow can come from tape transport or an off-centre record; quicker flutter often suggests mechanical transport instability. Neither proves cassette or vinyl alone.')
        return 'There was no stable reference tone that could be followed accurately enough to measure speed wobble. This is not evidence that the recording has no wow or flutter.'

    if key == 'Pitch / musical tuning':
        cents = m.get('deviation_cents')
        votes = m.get('votes')
        if isinstance(cents, (int,float)):
            direction = 'very close to normal concert pitch' if abs(cents) < 8 else 'a little flat' if cents < 0 else 'a little sharp'
            corr=m.get('hypothetical_correction_percent')
            speed_note = ('If speed alone caused this offset, the conditional playback correction would be '+f'{corr:+.2f}% (positive = faster, negative = slower). ' if isinstance(corr,(int,float)) else '')+'By itself this does not prove wrong playback speed. If many songs from the same source show the same shift, slow or fast playback becomes more plausible.'
            return (f'Instrumental peaks group around {cents:+.1f} cents from standard A=440 tuning'
                    + (f', using {votes} candidate peaks' if isinstance(votes,int) else '') + f'. That is {direction}. '
                    'A cent is one hundredth of a semitone, so 100 cents would equal one full semitone. '
                    'In plain language, a negative value means the whole recording sits slightly lower in pitch than expected, and a positive value means it sits slightly higher. '
                    + speed_note + ' The playback-speed card uses this only as a tentative fallback when no qualifying physical reference is available; otherwise it is comparison-only.')
        return 'The music did not contain a sufficiently consistent group of steady notes to estimate its overall tuning. Vocals, harmonics and instruments moving between notes make this uncertain.'

    if key == 'Playback speed':
        return detail or 'No usable speed measurement was found.'

    if key == 'Digital file history':
        facts = item.get('facts') if isinstance(item.get('facts'), dict) else {}
        codec = facts.get('codec')
        bitrate = facts.get('bitrate_kbps')
        encoder = facts.get('encoder')
        parts = ([str(codec).upper() + ' audio'] if codec else [])
        if bitrate:
            parts.append(f'{bitrate} kbps')
        if encoder:
            parts.append(f'encoder {encoder}')
        if parts:
            return ('This file is stored as ' + ', '.join(parts) + '. The bitrate in kbps is the amount of digital data per second, not the original recording quality. '
                    + (detail[:280] if detail else '') + (' '+item['prior_filter_history']['detail'] if item.get('prior_filter_history') else '') + ' Its encoding date is not the recording date; an old cassette could have been converted much later.')
        return detail or 'No reliable encoder or file age clue is present. A file timestamp rarely dates the original recording.'

    if key == 'Embedded metadata':
        entries = item.get('tags') if isinstance(item.get('tags'),list) else []
        samples = '; '.join(f'{x.get("field", "field")}: {str(x.get("value", ""))[:80]}' for x in entries[:2] if isinstance(x,dict))
        if entries:
            return (f'{len(entries)} readable tags were found in this file. '
                    + (f'Examples: {samples}. ' if samples else '')
                    + 'These can reveal sources and original filenames, but tags are editable and do not authenticate an artist. All fields appear in File details below.')
        return 'No readable text tags were found. This does not mean the recording never had tags; they may have been stripped in an earlier conversion.'

    if key == 'RDS / RadioText':
        decoded = item.get('decoded') if isinstance(item.get('decoded'),dict) else {}
        if decoded:
            samples = '; '.join(f'{k}: {str(v)[:80]}' for k,v in list(decoded.items())[:2])
            return f'FM broadcast metadata was decoded: {samples}. A station may send text that changes over time.'
        return ('No actual station text was recovered from the audio. A 19 kHz pilot or 57 kHz-band peak alone is not decoded RDS; '
                'most ordinary music recordings do not preserve the raw 57 kHz FM subcarrier. File tags are checked separately.')

    return detail or 'This was measured from the recording but does not by itself identify the original recording equipment.'


def card(label, item, key=None, evidence_plots=None):
    """One clear result, grey alternatives, two short measurements, one Why."""
    key = key or label
    item = item if isinstance(item, dict) else {}
    cls = badge_class(item)
    raw = str(item.get('result') or '').lower()
    m = item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
    positive = meaningful(item)
    icon = LABELS.get(key, (label, '&#9835;'))[1]
    result = display_result(key, item)
    pill = {'strong':'Clear finding', 'good':'Likely', 'maybe':'Tentative', 'none':'Not confirmed'}[cls]
    if key=='Vinyl rotation':
        from evidence_ui import rotation_assessment, displayed_cassette_candidate
        rpm_view=rotation_assessment(item)
        cassette_view=displayed_cassette_candidate(item)
        cls={'High':'strong','Possible':'good','Tentative':'maybe','Not detected':'none'}.get(rpm_view['certainty'],'none')
        pill={'strong':'Clear timing finding','good':'Likely timing finding','maybe':'Tentative','none':'Not confirmed'}[cls]
    if evidence_plots:
        cls += ' has-spectrogram'  # semantic marker; does NOT force a full-width card
    if key in ('Likely audio source','Analog wear / transport'):
        cls += ' ac-feature'

    # Options are evidence labels, not interactive buttons. Highlight exactly
    # one conclusion, including an explicit neutral/no-measurement outcome.
    available = {
        'Likely audio source': ['Vinyl / Record','Cassette / Tape','FM','AM','TV-related interference','Digital','Unclear'],
        'Analog wear / transport': ['Record-like','Tape-like','Mixed','No strong clue'],
        'Vinyl rotation': ['33⅓ RPM','45 RPM','78 RPM','80 RPM','Other RPM','No pattern'],
        'Disc surface noise': ['Crackle','No clear crackle'],
        'Background hiss': ['Hiss-like','No clear hiss','Unmeasurable'],
        'Possible tape dropouts': ['Dropouts','No dropouts'],
        'Audio bandwidth': ['Codec-compatible cutoff','Sharp cutoff','Limited highs','Wide range','Unclear'],
        'Likely power system': ['50 Hz','60 Hz','Unclear'],
        'Radio / TV signals': ['NTSC','PAL/SECAM','No signal','Unclear'],
        'FM stereo pilot': ['Detected','Not detected','Unavailable'],
        'NDR-style 10 kHz dip': ['Detected','Not detected','Unavailable'],
        'Stereo / phase': ['Mono','Dual mono','Stereo','Unclear'],
        'Wow and flutter': ['Detected','No clear wobble','Unmeasurable'],
        'Pitch / musical tuning': ['Near A440','Flat','Sharp','Unclear'],
        'Playback speed': ['Too slow','Too fast','Near normal','Unknown'],
        'Digital file history': ['Age clue','No age clue'],
        'Embedded metadata': ['Tags found','No tags'],
        'RDS / RadioText': ['Decoded','Possible signal','No RDS text','Unavailable'],
    }
    choice = None
    if key == 'Likely audio source':
        choice = next((v for v,w in [('Vinyl / Record','vinyl'),('Cassette / Tape','cassette'),('FM','fm radio'),
                                   ('AM','am radio'),('TV-related interference','tv-related'),('Digital','digital')] if w in raw), 'Unclear')
    elif key == 'Analog wear / transport':
        choice = 'Record-like' if 'record-like' in raw else 'Tape-like' if 'tape-like' in raw else 'Mixed' if 'mixed' in raw else 'No strong clue'
    elif key == 'Disc surface noise':
        choice = 'Crackle' if positive else 'No clear crackle'
    elif key == 'Background hiss':
        choice = 'Hiss-like' if positive else 'Unmeasurable' if item.get('certainty')=='Not measurable' else 'No clear hiss'
    elif key == 'Possible tape dropouts':
        choice = 'Dropouts' if positive else 'No dropouts'
    elif key == 'Audio bandwidth':
        choice = 'Codec-compatible cutoff' if 'codec-compatible' in raw else 'Sharp cutoff' if 'fm-like' in raw or 'fm-compatible' in raw or 'sharp cutoff' in raw else 'Wide range' if 'wide range' in raw else 'Limited highs' if any(t in raw for t in ('limited highs','narrow range','mp3-like')) else 'Unclear'
    elif key == 'Vinyl rotation':
        from evidence_ui import rotation_display
        choice = rotation_display(item)[1] or 'No pattern'
        if choice=='No pattern' and rpm_view['certainty']=='Tentative':choice='Unclear pattern'
        if choice=='Unclear pattern':available[key][-1]='Unclear pattern'
    elif key == 'Likely power system':
        choice = '50 Hz' if '50 hz' in raw else '60 Hz' if '60 hz' in raw else 'Unclear'
    elif key == 'Radio / TV signals':
        choice = 'NTSC' if 'ntsc' in raw else 'PAL/SECAM' if 'pal' in raw or 'secam' in raw else 'Unclear' if 'unavailable' in raw else 'No signal'
    elif key in ('FM stereo pilot', 'NDR-style 10 kHz dip'):
        if key=='FM stereo pilot' and item.get('certainty') in ('Possible','Tentative') and positive:
            available[key]=['Detected','Tentative' if item.get('certainty')=='Tentative' else 'Likely','Not detected','Unavailable']
            choice=available[key][1]
        else:choice = 'Detected' if positive else 'Unavailable' if item.get('certainty') == 'Not measurable' else 'Not detected'
    elif key == 'Stereo / phase':
        choice = 'Dual mono' if 'dual mono' in raw else 'Mono' if raw == 'mono' else 'Stereo' if raw == 'stereo' else 'Unclear'
    elif key == 'Wow and flutter':
        choice = 'Detected' if positive else 'Unmeasurable' if item.get('certainty') == 'Not measurable' else 'No clear wobble'
    elif key == 'Pitch / musical tuning':
        choice = 'Near A440' if 'near a440' in raw else 'Flat' if 'flat' in raw else 'Sharp' if 'sharp' in raw else 'Unclear'
    elif key == 'Playback speed':
        choice = 'Too slow' if 'slow' in raw else 'Too fast' if 'fast' in raw else 'Near normal' if ('near reference speed' in raw or 'near normal speed' in raw) else 'Unknown'
    elif key == 'Digital file history':
        choice = 'Age clue' if positive else 'No age clue'
    elif key == 'Embedded metadata':
        choice = 'Tags found' if item.get('tags') else 'No tags'
    elif key == 'RDS / RadioText':
        choice = 'Decoded' if item.get('decoded') else 'Possible signal' if positive else 'Unavailable' if item.get('certainty')=='Not measurable' else 'No RDS text'

    choices = available.get(key, [])
    weak_indication=any(e.get('strength')=='weak' and e.get('points',0)>0 for e in item.get('_origin_test_scores',[])) and not positive
    if weak_indication and choices:
        choices=[*choices,'Weak clue'];choice='Weak clue'
    selected_choices={choice}
    if key=='Likely audio source' and item.get('supported_stages'):
        mapping={'Vinyl / Record':'Vinyl / Record','Cassette / Tape':'Cassette / Tape','FM radio':'FM','AM radio':'AM','TV / Video signal':'TV-related interference','Digital source':'Digital'}
        selected_choices={mapping.get(m.get('source_rank'),'Unclear')} if m.get('source_rank') else {mapping.get(x.get('source'),'Unclear') for x in item['supported_stages']}
    options_html = ('<div class="ac-choices" role="group" aria-label="Possible outcomes">'
        + ''.join('<span class="ac-choice '+('ac-chosen' if opt in selected_choices else 'ac-muted')+'" '
                  + ('aria-current="true"' if opt in selected_choices else 'aria-current="false"')+'>'
                  + html.escape(opt)+'</span>' for opt in choices) + '</div>') if choices else ''

    short=[]
    def add_metric(name, value, fmt='{}'):
        if value is None or isinstance(value, bool):
            return
        try:
            rendered=fmt.format(value)
        except (ValueError,TypeError):
            return
        short.append((name, rendered))
    if key == 'Analog wear / transport':
        add_metric('Vinyl evidence points',m.get('record_score'),'{:.2f}')
        add_metric('Tape evidence points',m.get('tape_score'),'{:.2f}')
        add_metric('Treble dropout candidates',m.get('treble_dropouts'))
        add_metric('Full-level interruptions',m.get('dropouts'))
        add_metric('Coherent alignment frames',m.get('alignment_frames'))
        add_metric('Varying-delay excerpts',m.get('alignment_variable_sections'))
        add_metric('Quiet-part hiss',m.get('hiss_level_dbfs'),'{:.1f} dBFS')
        if isinstance(m.get('wobble_cents'),(int,float)):
            add_metric('Overall pitch wobble',m.get('wobble_cents'),'{:.2f} cents RMS')
    elif key == 'NDR-style 10 kHz dip':
        add_metric('Centre',m.get('notch_median_hz',m.get('notch_candidate_hz')),'{:,.0f} Hz')
        depth=m.get('notch_depth_db')
        total=m.get('notch_tested_sections')
        repeats=m.get('notch_sections')
        if isinstance(depth,(int,float)):
            info=f'{depth:.2f} dB'
            if isinstance(repeats,int) and isinstance(total,int) and total:
                info+=f' · {repeats}/{total} '+('five-second blocks' if m.get('notch_tier')=='whole_file_tentative' else 'sections')
            add_metric('Dip depth / persistence',info)
    elif key == 'Background hiss':
        if m.get('quiet_hiss_dbfs') is not None:
            add_metric('Noise level in quiet parts',m.get('quiet_hiss_dbfs'),'{:.1f} dBFS')
            add_metric('Quieter passages checked',m.get('quiet_frames'),'{} s')
    elif key == 'Audio bandwidth':
        add_metric('Upper-frequency reach',m.get('estimated_cutoff_khz'),'{:.1f} kHz')
        add_metric('FM edge decline',m.get('fm_edge_drop_db'),'{:.1f} dB')
        add_metric('AM edge decline',m.get('am_edge_drop_db'),'{:.1f} dB')
        add_metric('Raw spectral reach',m.get('raw_reach_khz'),'{:.2f} kHz')
        sh=m.get('stationary_upper_screen') or {}
        if sh.get('qualified'):
            add_metric('13–15 kHz noise-like shelf',sh.get('level_spread_db'),'{:.2f} dB variation')
        cf=m.get('codec_fingerprint') or {}
        if cf.get('sfb21_aligned'):add_metric('Codec clue','MP3 upper scalefactor band')
        elif cf.get('adaptive_codec_candidate'):add_metric('Codec clue','Adaptive spectral gaps / edges')
    elif key == 'Stereo / phase':
        add_metric('Stored channels',1 if raw=='mono' else 2 if raw in ('stereo','dual mono') else None)
        add_metric('Channel correlation',m.get('median_zero_corr',m.get('zero_corr',m.get('stereo_median_corr'))),'{:+.3f}')
        precise=item.get('coherent_delay') or {}
        if precise:
            from evidence_ui import phase_delay_text
            add_metric('Coherent phase delay',phase_delay_text(precise))
            if precise.get('median_ms') is not None:
                add_metric('Median shared delay',precise['median_ms'],'{:+.3f} ms')
                add_metric('Delay variation (10–90%)',precise['span_ms'],'{:.3f} ms')
            add_metric('Accepted phase frames',f"{precise.get('accepted',0)}/{precise.get('tested',0)}")
        else:
            add_metric('Coarse correlation lag',m.get('median_delay_ms',m.get('delay_ms')),'{:+.3f} ms')
    elif key == 'FM stereo pilot':
        add_metric('Measured peak',m.get('measured_hz'),'{:,.1f} Hz')
        add_metric('Peak above nearby sound',m.get('prominence_db'),'{:.1f} dB')
        add_metric('Residual level',m.get('residual_level_dbfs'),'{:.1f} dBFS')
        if m.get('residual_tested_frames'):add_metric('Stable frames',f"{m.get('residual_matching_frames',0)}/{m['residual_tested_frames']}")
    elif key == 'Possible tape dropouts':
        if positive:
            add_metric('Short interruptions',next((int(v) for v in re.findall(r'\d+',str(item.get('result','')))[:1]),None))
    elif key == 'Vinyl rotation':
        add_metric('Repeat rate (RPM equivalent)' if rpm_view.get('clock_like') else 'Preferred measured RPM' if rpm_view.get('harmonic_preference') else 'Primary measured RPM',rpm_view['rpm'],'{:.2f} RPM')
        if rpm_view.get('harmonic_preference'):
            add_metric('Related measured RPM',rpm_view['harmonic_preference']['anchor']['rpm'],'{:.2f} RPM')
        if not (item.get('low_rotation') or {}).get('selected') and cassette_view and (not rpm_view['rpm'] or abs(cassette_view['rpm']/rpm_view['rpm']-1)>.02):
            add_metric('Cassette candidate (tentative)',cassette_view['rpm'],'{:.2f} RPM')
        if rpm_view['rpm']:add_metric('Seconds per cycle' if rpm_view.get('clock_like') else 'Seconds per turn',60/rpm_view['rpm'],'{:.4f} s')
        if rpm_view.get('difference') is not None:add_metric('Difference from standard',rpm_view['difference'],'{:+.2f}%')
    elif key == 'Wow and flutter':
        add_metric('Wobble RMS',m.get('rms_cents'),'{:.2f} cents')
        add_metric('Wobble rate',m.get('rate_hz'),'{:.2f} Hz')
    elif key == 'Pitch / musical tuning':
        add_metric('Relative to A440',m.get('deviation_cents'),'{:+.1f} cents')
        add_metric('Peak votes',m.get('votes'))
        if m.get('local_only'):add_metric('Scope','Strongest local excerpt only')
        if isinstance(m.get('deviation_cents'),(int,float)):
            add_metric('Estimated tuning reference',440*2**(m['deviation_cents']/1200),'{:.2f} Hz (A)')
    elif key == 'Musical tempo':
        add_metric('Estimated BPM',m.get('bpm'),'{:.1f}')
        add_metric('Local tempo range',m.get('tempo_range'))
        add_metric('Tempo stability',m.get('tempo_stability'))
        add_metric('Local tempo spread',m.get('tempo_spread_percent'),'{:.2f}%')
        add_metric('Beat-grid timing scatter',m.get('refined_jitter_ms') if m.get('refined_jitter_ms') is not None else m.get('grid_jitter_ms'),'{:.1f} ms RMS')
    elif key == 'Musical key':
        add_metric('Alternative key',m.get('alternative_key'))
        add_metric('Tonal profile match',m.get('profile_match'),'{:.2f} / 1')
        if m.get('tested_excerpts'):add_metric('Matching excerpts',f"{m.get('matching_excerpts',0)}/{m['tested_excerpts']}")
    elif key == 'Signal quality checks':
        add_metric('Near-full-scale samples',m.get('near_full_scale_percent'),'{:.4f}%')
        add_metric('Exact digital silence',m.get('exact_silence_seconds'),'{:.2f} s')
        add_metric('Bass side / mid (40–150 Hz)',m.get('bass_side_mid_db'),'{:+.1f} dB')
    elif key == 'Playback speed':
        add_metric('Estimate basis',m.get('reference_kind'))
        add_metric('Apparent speed deviation',m.get('speed_error_percent'),'{:+.2f}%')
        add_metric('Conditional correction',m.get('correction_percent'),'{:+.2f}%')
        add_metric('Pitch offset from nearest semitone' if m.get('estimate_basis')=='musical_pitch' else 'Equivalent pitch offset',m.get('pitch_offset_cents'),'{:+.1f} cents')
        add_metric('Pitch cluster',m.get('pitch_cluster_percent'),'{:.1f}%')
        add_metric('Measured RPM',m.get('measured_rpm'),'{:.3f}')
        add_metric('Nominal RPM',m.get('nominal_rpm'),'{:.3f}')
    elif key == 'Likely audio source':
        if m.get('source_rank')!='Unknown':add_metric('Leading evidence strength', m.get('leading_score'), '{} points')
        freq=(item.get('frequency_clue') or {}).get('metrics') or {}
        add_metric('Filter edge / spectral reach',freq.get('estimated_cutoff_khz'),'{:.2f} kHz')
        add_metric('Raw spectral reach',freq.get('raw_reach_khz'),'{:.2f} kHz')
        add_metric('FM filter edge',freq.get('fm_edge_khz'),'{:.2f} kHz')
        add_metric('AM filter edge',freq.get('am_edge_khz'),'{:.2f} kHz')
        add_metric('Broad high-band excerpts',f"{freq.get('broad_high_sections')}/{freq.get('tested_sections')}" if freq.get('tested_sections') else None)
        add_metric('Channel format',(item.get('channel_format') or {}).get('result'))
    elif key == 'Embedded metadata':
        add_metric('Text fields',len(item.get('tags') or []))
        for tagname in ('Title','Artist'):
            entry=next((t for t in (item.get('tags') or []) if isinstance(t,dict)
                        and str(t.get('field','')).lower()==tagname.lower()),None)
            if entry is not None:
                add_metric(tagname,str(entry.get('value',''))[:100])
    elif key == 'RDS / RadioText':
        add_metric('Decoded groups',(m.get('rds_groups') if m else None))
    elif key == 'Digital file history':
        f = item.get('facts') if isinstance(item.get('facts'),dict) else {}
        add_metric('Encoder / software',f.get('encoder') or 'Not identified')
        add_metric('Bitrate',f.get('bitrate_kbps'),'{} kbps')
        if item.get('prior_filter_history'):
            add_metric('Earlier filter',item['prior_filter_history']['edge_khz'],'{} kHz (possible prior lossy processing)')

    quick_html = ('<div class="ac-quick">' + ''.join(
        '<div class="ac-quick-one"><span>'+html.escape(str(k))+'</span><strong>'+
        html.escape(str(v))+'</strong></div>' for k,v in short[:8 if key in ('Analog wear / transport','Likely audio source') else 4])+'</div>') if short else ''
    origin_summary=''
    if key=='Likely audio source':
        supports=[str(s).strip().rstrip('.') for s in (item.get('evidence') or []) if str(s).strip()]
        if item.get('competing_origins'):
            origin_summary='<div class="ac-origin-summary"><strong>Competing medium possibilities:</strong> the highest net score leads; alternatives do not establish multiple recording stages.</div>'
        elif len(item.get('supported_stages') or [])>1:
            origin_summary=('<div class="ac-origin-summary"><strong>Combined origin assessment:</strong> '
                'Highest net score first. Each finding has its own confidence level.</div>')
        elif supports:
            origin_summary=('<div class="ac-origin-summary"><strong>Leading finding:</strong> '
                +html.escape(str(m.get('source_rank') or item.get('result')))+' has the highest net score. The confidence grade reflects source-specific evidence.</div>')
        else:
            origin_summary='<div class="ac-origin-summary">No source-specific evidence is sufficient to identify an origin.</div>'
    if key=='Likely audio source' and item.get('tentative_lead_reasons'):
        reasons=item['tentative_lead_reasons']
        selected={x.get('source') for x in item.get('supported_stages',[])}
        notes=[str(k)+': '+str(v) for k,v in reasons.items() if k in selected]
        if notes:origin_summary+='<div class="ac-origin-summary"><strong>Tentative leads only:</strong> '+html.escape(' '.join(notes))+'</div>'
    if key=='Likely audio source' and m.get('fm_filter_unconfirmed'):
        origin_summary+='<div class="ac-origin-summary"><strong>FM-compatible filtering — reception unconfirmed.</strong> Encoding or another low-pass filter can produce this pattern.</div>'
    if key=='Likely audio source' and item.get('origin_selection_notes'):
        origin_summary+='<div class="ac-origin-summary">'+html.escape(' '.join(item['origin_selection_notes']))+'</div>'
    if key=='Likely audio source' and item.get('supported_stages'):
        from evidence_ui import origins_html
        origin_summary += origins_html(item)
    if key=='Likely audio source' and any(v.get('test')=='phase' and v.get('points',0)<0 for v in (item.get('score_contributions') or {}).get('AM radio',[])):
        origin_summary += '<div class="ac-origin-summary">Distinct stereo modestly weakens conventional mono AM reception; AM stereo and later mixing remain possible.</div>'
    rpm_graph=''
    if key=='Likely power system':
        rpm_graph='<p class="ac-timing-warning"><strong>Important:</strong> Electrical hum may have been introduced at any stage of recording, copying, playback or digitization. It does not necessarily identify the original recording location or original playback speed.</p>'
    detail_html = ''
    # Expert measurements are shown inside the SAME Why disclosure, below
    # the plain-language explanation. Never turn them into another tab.
    raw_notes=item.get('observations') if isinstance(item.get('observations'),list) else []
    # The first explanation covers the key finding. Only add raw observations
    # that show additional *relevant* evidence, not sample-rate boilerplate or
    # unrelated FFT thresholds. Make the purpose of the extra data explicit.
    # Show the actual measurement notes across every card, including negative
    # tests. Keep the user-friendly explanation and numerical data together.
    numeric_notes=[str(x) for x in raw_notes if str(x).strip()]
    if key not in ('Analog wear / transport','Likely audio source','Playback speed','Vinyl rotation','Likely power system','Audio bandwidth','Embedded metadata','Spectral fingerprints','Broadcast fingerprints'):
        from evidence_ui import finding_data
        detail_html += finding_data(item)
    if key=='Analog wear / transport' and item.get('analog_measurements'):
        from evidence_ui import analog_html
        detail_html += analog_html(item)
    if key=='Vinyl rotation':
        from evidence_ui import rotation_html, rotation_graph_html, cassette_mechanism_html, prefer_record_diagram, cassette_alternatives_html, click_timing_gauge
        rpm_graph=rotation_graph_html(item)
        if rpm_view['rpm']:
            note='Measured using '+rpm_view['method'].lower()+'. '
            if (item.get('click_chance') or {}).get('tempo_related'):note+='Musical tempo is close to the click rate; non-random does not mean mechanical. '
            if rpm_view.get('clock_like'):note+='Strong local timing; physical origin remains unconfirmed. Percussion cannot be excluded. '
            if rpm_view.get('harmonic_preference'):note+='Matching burst and texture rates favour this measured harmonic; the related rate remains a plausible alternative. '
            elif cassette_view and cassette_view.get('harmonic_alternative'):note+='The primary and cassette candidate rates are harmonically related; a disc is not established. '
            if rpm_view.get('nominal') is not None:note+='The standard speed is an interpretation, not a measured original speed. '
            mech=item.get('mechanical_interpretation') or {}
            if any(v.get('rhythm_like') for v in item.get('click_matches',[])):note+='Some fitted clicks coincide with musical rhythm; those fits cannot support vinyl RPM or playback speed. '
            if mech.get('roller_candidate') and not prefer_record_diagram(item):note+='Possible cassette roller mechanism; repetition alone does not establish the source or tape position. '
            elif mech.get('cassette_candidate') and not prefer_record_diagram(item):note+='Possible cassette mechanism; repetition alone does not establish the source. '
            if mech and not any(mech.get(k) for k in ('click_record','event_record','texture_record')):note+='No confirmed record rotation. '
            if rpm_view['conflict']:note+='The timing fits disagree or have competing speeds; the result is tentative. '
            elif rpm_view['certainty']=='Tentative' and not rpm_view.get('clock_like'):note+='The evidence is not strong enough for a clear finding. '
            if rpm_view.get('click_rpm') and rpm_view.get('noise_rpm'):note+=f"Clicks: {rpm_view['click_rpm']:.2f} RPM; surface noise: {rpm_view['noise_rpm']:.2f} RPM. "
            if not rpm_view.get('click_rpm'):note+='No confirmed repeating click sequence. '
            if rpm_view.get('event_rpm'):note+=f"Event-first noise fit: {rpm_view['event_rpm']:.2f} RPM. "
            if not rpm_view.get('noise_rpm'):note+='No corroborating continuous-noise autocorrelation pattern. '
            from evidence_ui import concise_text
            rpm_graph=cassette_alternatives_html(item)+cassette_mechanism_html(item)+rpm_graph+'<p>'+html.escape(concise_text(note,2,280))+'</p>'
        rpm_graph=click_timing_gauge(item,rpm_view)+rpm_graph
        if (item.get('low_rotation') or {}).get('selected'):
            from low_rotation import explain
            rpm_graph='<p>'+html.escape(explain(item['low_rotation']))+'</p>'
        from evidence_ui import groove_headline
        rpm_graph += groove_headline(item)
        detail_html += rotation_html(item,show_graph=False)
    if key=='Audio bandwidth':
        from evidence_ui import bandwidth_html
        detail_html += bandwidth_html(item)
    if key in ('Spectral fingerprints','Broadcast fingerprints','Likely power system'):
        from evidence_ui import fingerprint_html
        data=item.get('spectral_fingerprints') or item
        detail_html += fingerprint_html(data,'electrical' if key=='Likely power system' else 'broadcast' if key=='Broadcast fingerprints' else 'other')
    if key=='Likely power system':
        from evidence_ui import table, mains_comb_html
        detail_html = mains_comb_html(item)+detail_html
        detail_html += ('<div class="ac-measure-head">Mains frequency by country / region</div>'
            +table(('Frequency','Country and regional examples'),[
                ('50 Hz — Europe / Asia','United Kingdom, Ireland, France, Germany, Spain, Italy, Portugal, Netherlands, Belgium, Switzerland, Austria, Poland, Sweden, Norway, Finland, Russia, Ukraine; China, India, Pakistan, Vietnam, eastern Japan (Tokyo); Australia, New Zealand, South Africa, Egypt, Argentina, Chile.'),
                ('60 Hz — Americas / parts of Asia','United States, Canada, Mexico, Brazil, Colombia, Venezuela, Peru, Ecuador, Costa Rica, Guatemala, Panama, Dominican Republic; South Korea, Taiwan, Philippines, western Japan (Osaka).')])
            +'<p>Examples, not exhaustive. Japan uses both frequencies. Local exceptions exist; hum may have been introduced during copying or digitization and does not establish the artist\'s location.</p>')
    if key=='Stereo / phase':
        from evidence_ui import phase_delay_html
        detail_html=phase_delay_html(item.get('coherent_delay'))+detail_html
    if key=='Playback speed':
        from evidence_ui import speed_html
        detail_html += speed_html(item)
    if key=='Embedded metadata' and isinstance(item.get('tags'),list) and item['tags']:
        tagrows=[]
        for entry in item['tags']:
            if not isinstance(entry,dict):
                continue
            field=html.escape(str(entry.get('field','(unlabelled)')))
            value=html.escape(str(entry.get('value','')))
            source=html.escape(str(entry.get('source','')))
            tagrows.append('<div class="ac-tag-field"><strong>'+field+'</strong>'
                           +'<span>'+value+'</span><small>'+source+'</small></div>')
        detail_html += ('<div class="ac-measure-head">Embedded text fields</div>'
                        '<div class="ac-tag-fields">'+''.join(tagrows)+'</div>')
    graph_html=''
    if evidence_plots and key!='Vinyl rotation':
        for entry in evidence_plots[:4 if key=='Likely audio source' else 3 if key=='Likely power system' else 2]:
            img=entry.get('image_base64','')
            if not isinstance(img,str) or not re.fullmatch(r'[A-Za-z0-9+/=]{100,400000}',img):
                continue
            measured_caption=str(entry.get('caption',''))
            if key == 'Stereo / phase':
                measured_caption='Coarse correlation example; separate from the two-band phase-fit measurements. ' + measured_caption
            elif key == 'NDR-style 10 kHz dip':
                measured_caption=('Example sampled excerpt; full-file result uses independent five-second blocks. ' if m.get('notch_tier')=='whole_file_tentative' else 'Strongest excerpt shown; the centre above summarizes all qualifying excerpts. ') + measured_caption
            caption=html.escape(measured_caption)
            graph_html += ('<figure class="ac-evidence"><img loading="lazy" '
                            'alt="Measured evidence from the uploaded file" '
                            f'src="data:image/png;base64,{img}" /><figcaption>{caption}</figcaption></figure>')
    if key=='Likely audio source':
        from evidence_ui import origin_details, origin_totals, origin_score_chart, frequency_guide_html, frequency_conclusion
        # Compact headline; frequency evidence is immediately visible inside Why.
        freq_item=item.get('frequency_clue') or {}
        freq_metrics=freq_item.get('metrics') or {}
        spectrum=('<div class="ac-measure-head">Spectrogram &amp; frequency interpretation</div>'
                  +(graph_html or '<p>No spectrogram is available for this analysis.</p>')
                  +'<p class="ac-spectrum-interpretation"><strong>Measured frequency response:</strong> '
                  +html.escape(frequency_conclusion(freq_metrics,m,freq_item.get('result')))+'.</p>'
                  +frequency_guide_html())
        detail_html = origin_summary + quick_html + detail_html
        detail_html += '<div class="ac-measure-head">Evidence by result</div>'+origin_details(item,nested=True)
        detail_html += '<details class="ac-origin-evidence-group"><summary>Complete scoring breakdown &amp; conclusion</summary>'+origin_totals(item)+'</details>'
        quick_html=''
        origin_summary=origin_score_chart(item)
    else:
        detail_html += graph_html
    if key!='Likely audio source':
        from evidence_ui import concise_text, finding_data
        # Show measurements before explanation, even when detector status is negative.
        scored=item.get('_origin_test_scores') or []
        if scored:
            reasons=list(dict.fromkeys(concise_text(e.get('reason'),1,220) for e in sorted(scored,key=lambda e:-abs(e.get('points',0))) if e.get('points')))
            interpretation=' '.join(reasons[:2]) or concise_text(item.get('detail') or item.get('result'),2,280)
            totals={}
            for e in scored:totals[e['source']]=round(totals.get(e['source'],0)+e['points'],2)
            score_line='; '.join(f'{name} {v:+.2f}' for name,v in totals.items() if v) or '0 points'
            if any(e.get('strength')=='weak' and e['points']>0 for e in scored) and not positive:
                pill='Tentative clue';cls=cls.replace('none','maybe');result={'FM stereo pilot':'Tentative FM pilot clue','NDR-style 10 kHz dip':'Tentative 10 kHz dip','Radio / TV signals':'Tentative TV signal','Wow and flutter':'Tentative pitch instability'}.get(key,'Tentative clue — '+result)
            detail_html+='<p><strong>Applied weight:</strong> '+html.escape(score_line)+'.</p>'
        elif key!='Vinyl rotation':
            interpretation=concise_text(item.get('detail') or item.get('result') or why(key,item),2,280)
            if key in ('FM stereo pilot','NDR-style 10 kHz dip','Radio / TV signals','RDS / RadioText','Stereo / phase','Wow and flutter','Audio bandwidth'):
                detail_html+='<p><strong>Applied weight:</strong> 0 points.</p>'
    if key=='Playback speed' and item.get('agreement_summary'):
        rpm_graph='<p class="ac-speed-summary"><strong>Agreement check:</strong> '+html.escape(item['agreement_summary'])+'</p>'
    if key=='Playback speed' and item.get('shifted_disc_candidate'):
        q=item['shifted_disc_candidate']
        rpm_graph+='<p class="ac-timing-warning"><strong>Conditional disc speed:</strong> '+html.escape(f"{q['rpm']:.2f} measured RPM ≈ {q['nominal']:.2f} RPM at {q['speed_error_percent']:+.2f}% speed; correction {q['correction_percent']:+.2f}%. Tuning agrees modulo semitones. Not a confirmed physical reference.")+'</p>'

    if key=='Musical tempo' and item.get('main_note'):
        rpm_graph='<p>'+html.escape(item['main_note'])+'</p>'
        if m.get('rpm_tempo_relation'):rpm_graph+='<p>'+html.escape(m['rpm_tempo_relation'])+'; check for rhythmic interference.</p>'
    from evidence_ui import plain_finding_reason
    reason=plain_finding_reason(key,item,why(key,item))
    detail_html='<p class="ac-why-reason"><strong>'+html.escape(reason)+'</strong></p>'+detail_html
    if key=='Likely audio source':
        detail_html=spectrum+detail_html
    disclosure='Why?'
    origin_class=' ac-origin' if key=='Likely audio source' else ''
    return (f'<section class="ac-card {cls}{origin_class}">'
            f'<div class="ac-top"><span class="ac-icon">{icon}</span>'
            f'<span class="ac-label">{html.escape(label)}</span>'
            f'<span class="ac-pill">{pill}</span></div>'
            f'{options_html}'
            f'<div class="ac-result">{html.escape(result)}</div>'
            f'{quick_html}'
            f'{origin_summary}'
            f'{rpm_graph}'
            f'<details><summary>{disclosure}</summary>{detail_html}</details>'
            '</section>')



def summary(found):
    found = found if isinstance(found,dict) else {}
    statements=[]
    source=found.get('Likely audio source') or {}
    statements.append(str(source.get('result') or 'Source unknown'))
    notch=found.get('NDR-style 10 kHz dip') or {}
    if meaningful(notch):
        center=(notch.get('metrics') or {}).get('notch_median_hz')
        statements.append(f'Tentative 10 kHz dip near {center:,.0f} Hz' if notch.get('certainty')=='Tentative' and isinstance(center,(int,float)) else f'10 kHz-band dip detected near {center:,.0f} Hz' if isinstance(center,(int,float)) else '10 kHz-band dip detected')
    return ' · '.join(statements)


def combine_stereo_phase(stereo, phase):
    """One honest recording-format result with phase as a supporting measurement.

    Stereo correlation is not itself a diagnosis of a faulty phase relationship.
    Values reflect the sampled FILE, not necessarily an original master tape.
    """
    stereo = stereo if isinstance(stereo,dict) else {}
    phase = phase if isinstance(phase,dict) else {}
    f = str(stereo.get('result') or 'Unclear')
    p = str(phase.get('result') or 'Unclear')
    fm = stereo.get('metrics') if isinstance(stereo.get('metrics'),dict) else {}
    pm = phase.get('metrics') if isinstance(phase.get('metrics'),dict) else {}
    if f == 'Mono':
        state = 'Mono'
        line = 'One stored audio channel; left/right phase cannot be measured.'
    elif 'dual mono' in f.lower():
        state = 'Dual mono'
        line = 'Two stored channels contain virtually identical sound.'
    elif f == 'Stereo':
        state = 'Stereo'
        line = 'The file contains two measurably different channels.'
    else:
        state = 'Unclear'
        line = 'The stored channel arrangement could not be classified reliably.'
    return {'result':state, 'certainty':stereo.get('certainty','Unclear'),
            'detail':line, 'format_result':f, 'phase_result':p,
            'coherent_delay':phase.get('coherent_delay'),
            'metrics':{**fm, **pm, 'phase_classification':p, 'format_classification':f},
            'observations':list(stereo.get('observations') or [])+list(phase.get('observations') or [])}


def sorted_findings(rows):
    items = dict(rows or [])
    items['Stereo / phase'] = combine_stereo_phase(
        items.get('Stereo format',{}),items.get('Stereo phase / delay',{}))
    fingerprints=items.get('Spectral fingerprints') or {}
    known=fingerprints.get('known') or []
    broadcast_candidates=[v for v in known if v.get('nominal_hz') not in (50,60,100,120)]
    other=fingerprints.get('unidentified') or []
    items['Broadcast fingerprints']={**fingerprints,'result':f'{len(broadcast_candidates)} persistent candidate(s)' if broadcast_candidates else 'No additional broadcast fingerprints','certainty':'Possible' if broadcast_candidates else 'Not detected'}
    items['Spectral fingerprints']={**fingerprints,'result':f'{len(other)} unidentified recurring features' if other else 'No unidentified recurring features','certainty':'Possible' if other else 'Not detected'}
    items['Likely power system']={**(items.get('Likely power system') or {}),'spectral_fingerprints':fingerprints}
    source=dict(items.get('Likely audio source') or {})
    source.setdefault('analog_wear',items.get('Analog wear / transport') or {})
    source.setdefault('frequency_clue',items.get('Audio bandwidth') or {})
    source.setdefault('channel_format',items.get('Stereo format') or {})
    source.setdefault('rotation_evidence',items.get('Vinyl rotation') or {})
    source.setdefault('signal_quality',items.get('Signal quality checks') or {})
    items['Likely audio source']=source
    order = list(LABELS)
    levels = {'strong': 3,'good': 2,'maybe': 1,'none': 0}
    # Source always first. A real NDR notch should be easy to find rather than
    # buried among unrelated cards. Other supported clues come before unknowns.
    def rank(key):
        if key == 'Likely audio source':
            return (-3,0,0)
        if key == 'NDR-style 10 kHz dip' and meaningful(items.get(key)):
            return (-2,0,0)
        return (-1,-levels[badge_class(items.get(key,{}))],order.index(key))
    return [(key,items.get(key,{'certainty':'Unclear','result':'Unclear'})) for key in sorted(order,key=rank)]


# Complete frozen reports and live reports use identical measured cards.
RESULT_GROUPS = [
    ('Origins',['Likely audio source']),
    ('Mechanical repetition',['Vinyl rotation']),
    ('Electrical fingerprints',['Likely power system']),
    ('Broadcast fingerprints',['FM stereo pilot','Radio / TV signals','NDR-style 10 kHz dip','RDS / RadioText','Broadcast fingerprints']),
    ('Playback speed',['Playback speed','Wow and flutter']),
    ('Musical characteristics',['Musical tempo','Musical key','Pitch / musical tuning']),
    ('Stereo characteristics',['Stereo / phase']),
    ('Digital file history',['Digital file history','Embedded metadata']),
    ('Other findings',['Signal quality checks','Spectral fingerprints']),
]


def result_sections(report, *, public=False):
    lookup=dict(sorted_findings(report.get('rows', [])))
    meta=report.get('meta',{})
    plots=meta.get('spectrograms') or {}
    if isinstance(meta.get('embedded_metadata'),dict):
        lookup['Embedded metadata']=meta['embedded_metadata']
    if isinstance(meta.get('file_history'),dict):
        lookup['Digital file history']=meta['file_history']
    if isinstance(meta.get('rds'),dict):
        lookup['RDS / RadioText']=meta['rds']
    source=lookup.get('Likely audio source') or {}
    tests_by_key={'Vinyl rotation':('rotation','mechanical_rotation'), 'FM stereo pilot':('pilot',), 'NDR-style 10 kHz dip':('notch',), 'Radio / TV signals':('tv',), 'RDS / RadioText':('rds',), 'Stereo / phase':('phase','alignment','digital_stereo'), 'Wow and flutter':('wow','digital_stability'), 'Audio bandwidth':('bandwidth','digital_highs','digital_filter'), 'Broadcast fingerprints':('pilot_notch','am_stereo','am_whistle','fm_reception')}
    for key,tests in tests_by_key.items():
        if key not in lookup:continue
        lookup[key]={**lookup[key],'_origin_test_scores':[dict(e,source=name) for name,entries in (source.get('score_contributions') or {}).items() for e in entries if e.get('test') in tests and e.get('points')]}
    sections=[]
    for title,keys in RESULT_GROUPS:
        if title=='Other findings':
            from evidence_ui import other_findings_html
            markup='<div class="ac-grid">'+other_findings_html(lookup.get('Signal quality checks'),lookup.get('Spectral fingerprints'))+'</div>'
        else:
            markup='<div class="ac-grid">'+''.join(card(LABELS[key][0],lookup.get(key,{}),key,evidence_plots=(plots.get('Stereo phase / delay',[]) if key=='Stereo / phase' else plots.get(key,[]))) for key in keys)+'</div>'
        if title=='Other findings':
            from evidence_ui import provenance_html
            markup=markup[:-6]+provenance_html(report.get('rows',[]))+'</div>'
        sections.append({'title':title,'html':markup})
        if title=='Origins':
            from evidence_ui import disc_material_card
            disc=disc_material_card(source)
            if disc:
                sections.append({'title':'Vinyl / acetate tests (BETA)','html':'<div class="ac-grid">'+disc+'</div>'})
    sections.extend(report_detail_sections(report))
    return sections


def report_detail_sections(report):
    """The same complete, escaped diagnostic disclosures for live and saved views."""
    from evidence_ui import table, echo_diagnostics_html
    meta=report.get('meta',{})
    raw=dict(report.get('rows',[]))
    info=(meta.get('file_history') or {}).get('facts') or {}
    tags=meta.get('embedded_metadata') or raw.get('Embedded metadata') or {}
    rds=meta.get('rds') or raw.get('RDS / RadioText') or {}
    def val(k):
        v=meta.get(k)
        return 'Unavailable' if v is None or v=='' else v
    def section(title, body):
        return {'title':title,'html':'<div class="ac-grid"><section class="ac-card ac-feature">'+body+'</section></div>'}
    def subsection(title,body):
        return '<div class="ac-measure-head">'+html.escape(title)+'</div>'+body
    def fields(data):
        return table(('Field','Value'),list(data.items())) if isinstance(data,dict) else ''
    def records(data):
        if not data:return ''
        if isinstance(data,dict):return fields(data)
        if isinstance(data,list) and all(isinstance(row,dict) for row in data):
            keys=list(dict.fromkeys(k for row in data for k in row))
            return table(keys,[[row.get(k,'') for k in keys] for row in data])
        return '<ul>'+''.join('<li>'+html.escape(str(row))+'</li>' for row in data)+'</ul>'
    detail=table(('Measurement','Value'),[
        ('Codec',val('codec')),('Bitrate (kbps)',info.get('bitrate_kbps','Unavailable')),
        ('Sample rate (Hz)',val('input_rate')),('Channels',val('channels')),
        ('Container',val('container')),('Sample type',val('sample_fmt')),
        ('Stored bit depth',val('bits_per_sample')),('Size (bytes)',val('file_size_bytes')),
        ('Recording duration (s)',val('duration')),('Analysis mode',val('analysis_mode')),
        ('Detailed coverage (s)',val('analyzed_seconds')),('Rotation coverage (s)',meta.get('rotation_coverage_seconds',meta.get('analyzed_seconds','Unavailable'))),
        ('Fingerprint coverage (s)',val('full_scan_seconds'))])
    notes=(raw.get('Likely audio source') or {}).get('observations') or []
    detail+=''.join('<p>'+html.escape(str(note))+'</p>' for note in notes[:3])
    detail+=echo_diagnostics_html(raw.get('Analog wear / transport') or {})
    entries=tags.get('tags') or []
    detail+=subsection('Embedded fields: '+str(len(entries)), '<p>Editable file tags, not authenticated song identifications. All extracted readable text fields are shown; binary artwork is not included. The metadata parser limits the number and length of readable fields.</p>'+ (table(('Field','Value','Source'),[(e.get('field',''),e.get('value',''),e.get('source','')) for e in entries if isinstance(e,dict)]) if entries else '<p>No readable embedded text fields found.</p>'))
    if tags.get('truncated'):detail+='<p>Metadata extraction reached its field limit; additional fields were omitted by the parser.</p>'
    if meta.get('ndr_screening'):detail+=subsection('10 kHz notch screening (independent excerpts)','<p>A notch alone does not prove NDR origin.</p>'+records(meta['ndr_screening']))
    spectral=meta.get('extended_spectral_screen') or {}
    if spectral.get('notch'):detail+=subsection('Whole-recording 10 kHz persistence screen',fields(spectral['notch']))
    if spectral.get('stationary_upper'):detail+=subsection('Upper-band stationary noise screen (13–15 kHz)','<p>A noise-like shelf is not proof of broadcast reception or magnetic hiss.</p>'+fields(spectral['stationary_upper']))
    detail+=subsection('Decoded over-the-air RDS',fields(rds.get('decoded')) if isinstance(rds.get('decoded'),dict) and rds['decoded'] else '<p>No on-air RadioText, station name or RT+ artist/title was decoded.</p>')
    if meta.get('sampled_intervals'):detail+=subsection('Detailed analysis intervals',records(meta['sampled_intervals']))
    sections=[section('File details & all embedded tags','<details><summary>File characteristics, tags and detailed diagnostics</summary>'+detail+'</details>')]
    timing=meta.get('analysis_timing') or {}
    issues=meta.get('nonfatal_issues') or []
    if timing or issues or meta.get('graph_warning'):
        body=''
        if timing:
            body+=subsection('Analysis timing (server)','<p>Total: '+html.escape(str(timing.get('total_seconds','Unavailable')))+' seconds. Upload and browser rendering are not included.</p>'+records(timing.get('stages')))
        if meta.get('graph_warning'):body+='<p><strong>Graph warning:</strong> '+html.escape(str(meta['graph_warning']))+'</p>'
        if issues:body+=subsection('Optional check diagnostics',records(issues))
        sections.append(section('Analysis timing & diagnostics','<details><summary>Server timing and optional check diagnostics</summary>'+body+'</details>'))
    return sections


def report_config():
    # Derive the real public app URL automatically; no Streamlit secrets.
    try:
        return ReportConfig.from_url(st.context.url)
    except (ReportError, AttributeError, RuntimeError):
        return None


def recording_provenance_code(report):
    from provenance import extract,encode
    p=extract(report.get('rows',[]))
    return encode(p) if p else None


def provenance_compare_controls(code):
    if not code:return
    from provenance import decode,compare,MAX_CODE
    with st.expander('Copy or compare provenance fingerprint', expanded=False):
        st.code(code,language=None)
        st.caption('Copy the ACF1 or ACF2 code from another AudioCheQ report. The code contains technical readings only. Compare the measurements, not the characters in the code.')
        with st.form('provenance_compare_'+code[-12:]):
            other=st.text_area('Other recording fingerprint',max_chars=MAX_CODE+20,placeholder='ACF2-…')
            submitted=st.form_submit_button('Compare recording origins')
        if not submitted:return
        try:
            result=compare(decode(code),decode(other))
        except ValueError as exc:
            st.error(str(exc));return
        st.metric('Technical similarity (not probability)',f"{result['similarity']}/100" if result['similarity'] is not None else 'Unavailable')
        st.caption(f"{result['coverage']}% of weighted feature coverage · {result['groups']} comparable evidence families · {result['distinctive_groups']} more distinctive matching families")
        st.markdown('**'+result['label']+'**')
        if result['measurements']:
            st.table([{'Test':v['feature'],'This recording':v['a'],'Other recording':v['b'],'Similarity':f"{v['score']}/100",'Weight':v['weight']} for v in result['measurements']])
        if result['only_a']:st.caption('Only measured here: '+', '.join(result['only_a']))
        if result['only_b']:st.caption('Only measured in other recording: '+', '.join(result['only_b']))
        st.caption('A high score with little shared coverage is weak evidence. Matching hum, pilot and bandwidth can be common across unrelated recordings; different transfers can alter the same tape. This beta is not a calibrated probability or proof of the same date, tape or equipment.')


def render_shared_report(config, report_id):
    st.markdown('<div class="ac-heading">Published analysis</div>',unsafe_allow_html=True)
    if config is None:
        st.info('The app URL is unavailable. Open AudioCheQ directly in your browser.')
        if st.button('Return to AudioCheQ',key='report_home'):
            st.query_params.clear();st.rerun()
        return
    st.link_button('Analyze another recording with AudioCheQ',config.app_url)
    try:
        report=local_reports().load(report_id)
    except ReportError as exc:
        st.error(str(exc));return
    st.markdown('<div class="ac-heading">'+html.escape(report['name'])+'</div>',unsafe_allow_html=True)
    st.caption('Saved analysis · Engine '+report['analyzer_version']+' · Published '+report['published_at']+(f" · Duration: {report['duration']:.1f} s" if isinstance(report.get('duration'),(int,float)) else ''))
    if report.get('source_url'):
        st.link_button('Open public audio source',report['source_url'])
    st.caption('This is a temporary saved snapshot, not a new analysis. It may disappear after a restart or storage cleanup. Audio is not stored. New reports include readable embedded file tags and decoded station text; older reports may omit them. Heuristic evidence scores are not measured probabilities.')
    for sec in report['sections']:
        st.markdown('<div class="ac-heading">'+html.escape('Origins' if sec['title']=='Recording origins' else sec['title'])+'</div>',unsafe_allow_html=True)
        # st.html sanitizes stored HTML and does not run JavaScript. Never
        # pass remote HTML to unsafe_allow_html=True.
        st.html(sec['html'],unsafe_allow_javascript=False)
        if sec['title'] in ('Other findings','Stereo & recording provenance') and report.get('provenance_code'):
            provenance_compare_controls(report['provenance_code'])
    st.link_button('Open AudioCheQ — analyze your own audio',config.app_url)


def publish_controls(report, config):
    if config is None:
        st.caption('Public report sharing is unavailable because the app URL could not be detected.')
        return
    with st.expander('Save & share results publicly'):
        existing=st.session_state.get('published_report')
        if existing:
            st.success('Temporary public report saved.')
            st.link_button(existing['name'],existing['url'])
            st.code(existing['url'],language=None)
            return
        st.caption('Saving is optional. The public filename, measurements, graphs, readable embedded file tags (including comments and identifiers), and decoded RadioText are stored temporarily on this app server. The audio itself is not saved. Anyone with the link can view or copy all these details. Review File details & all embedded tags before publishing; do not publish if any information is private. Links can stop working after a restart, redeployment or storage cleanup.')
        with st.form('publish_analysis_report'):
            name=st.text_input('Public recording / audio filename',value=str(report.get('name','Recording')).replace(chr(92),'/').rsplit('/',1)[-1][:240])
            source_url=st.text_input('Public audio source URL (optional)',placeholder='https://...')
            consent=st.checkbox('I agree to publish the recording name, all analysis results, embedded file tags, decoded station text and optional source link publicly.')
            submitted=st.form_submit_button('Publish public results')
        if submitted:
            if not consent:
                st.warning('Confirm that you want to publish this report publicly.');return
            try:
                with st.spinner('Saving temporary report...'):
                    snapshot=new_snapshot(name,source_url,report.get('meta',{}).get('analyzer_version',ANALYZER_VERSION),result_sections(report,public=True),duration=float(report.get('meta',{}).get('duration',0)),provenance_code=recording_provenance_code(report))
                    report_id=local_reports().save(snapshot)
                st.session_state.published_report={'name':snapshot['name'],'url':config.link(report_id)}
                st.success('Temporary public report saved.')
                st.link_button(snapshot['name'],config.link(report_id))
                st.code(config.link(report_id),language=None)
            except ReportError as exc:st.error(str(exc))
            except Exception:
                LOGGER.exception('Public report rendering failed')
                st.error('The report could not be published. Your analysis is still available.')


def upload_error_html(message):
    text=html.escape(str(message))
    return ('<div class="ac-upload-error" role="alert"><strong>Upload or analysis could not be completed</strong><p>'+text+'</p><p>Choose a supported audio file no larger than 12 MB and no longer than five minutes, then try again.</p></div>')


publishing_config=report_config()
shared_id=getattr(st,'query_params',{}).get('report')
if shared_id is not None:
    render_shared_report(publishing_config,shared_id)
    st.stop()

st.markdown('<div class="ac-heading">Analyze a recording</div>', unsafe_allow_html=True)
file_tab = st.container()
with file_tab:
    if st.session_state.report_error:
        st.markdown(upload_error_html(st.session_state.report_error), unsafe_allow_html=True)
    mobile_status = st.session_state.get("mobile_upload_status")
    if mobile_status:
        st.markdown('<div class="ac-status" role="status"><span class="ac-status-icon" aria-hidden="true">&#10003;</span><span>' + html.escape(str(mobile_status)) + '</span></div>', unsafe_allow_html=True)
    payload = None
    try:
        payload = mobile_picker(key=f"mobile_audio_{st.session_state.mobile_upload_nonce}")
    except Exception:
        LOGGER.exception("Mobile compatibility picker could not initialize")
        st.warning("Upload interface unavailable. Verify that mobile_uploader/index.html has been deployed.")
    if st.button("Reset upload / clear results", key="reset_mobile_upload"):
        st.session_state.report = None
        st.session_state.report_error = None
        st.session_state.pop("published_report", None)
        st.session_state.pop("mobile_upload_status", None)
        st.session_state.mobile_upload_nonce += 1
        payload = None
        gc.collect()
        st.rerun()
    if payload is not None:
        # The component value is transient. Rotate its widget key after
        # every attempted transfer, including rejection or server busy.
        st.session_state.report_error = None
        st.session_state.pop("mobile_upload_status", None)
        try:
            with analysis_slot():
                st.session_state.report = None
                with tempfile.TemporaryDirectory(prefix="audiocheq_mobile_") as td:
                    path, name = write_mobile_upload(payload, td, MAX_BYTES)
                    LOGGER.warning("Mobile transfer received and validated (%s, %s bytes)", path.suffix, path.stat().st_size)
                    payload = None
                    st.markdown('<div class="ac-status ac-status--info" role="status">File received by the server. Audio analysis has started.</div>', unsafe_allow_html=True)
                    with st.spinner("Analyzing recording..."):
                        rows, meta = analyze_path(path, name, charts=True, mode="adaptive")
                    store_report(rows, meta, name, "Mobile compatibility upload")
                    del rows, meta
                st.session_state.mobile_upload_status = "Analysis completed. Results are below."
        except AnalysisBusy as exc:
            st.session_state.report_error = str(exc) + " Select the mobile file again when ready."
        except ValueError as exc:
            LOGGER.warning("Mobile transfer or audio validation rejected: %s", type(exc).__name__)
            st.session_state.report_error = str(exc)
        except MemoryError:
            LOGGER.exception("Mobile analysis ran out of memory")
            st.session_state.report_error = "Server memory limit reached. Try a smaller recording."
        except Exception as exc:
            LOGGER.exception("Mobile compatibility analysis failed")
            st.session_state.report_error = f"Analysis could not finish ({type(exc).__name__}). See Manage app > Logs."
        payload = None
        st.session_state.mobile_upload_nonce += 1
        st.session_state.upload_nonce += 1
        st.session_state.pop("received_token", None)
        gc.collect()
        log_memory("mobile transfer cleared; resetting picker")
        st.rerun()

report = st.session_state.report
if report:
    meta = report.get("meta", {})
    if meta.get("graph_warning"):
        st.warning(str(meta["graph_warning"]))
    if meta.get("nonfatal_issues"):
        issues = meta["nonfatal_issues"]
        st.info(f"{len(issues)} optional forensic check(s) could not run; other results remain available.")
        with st.expander("Optional check diagnostics"):
            for issue in issues:
                st.write(str(issue))
    name = html.escape(str(report.get("name", "Recording")))
    duration = float(meta.get("duration", 0))
    st.markdown('<div class="ac-heading">Analysis results</div>', unsafe_allow_html=True)
    timing=meta.get("analysis_timing") or {}
    elapsed=timing.get("total_seconds")
    elapsed_label=f" &middot; Analysis: {elapsed:.1f} sec" if isinstance(elapsed,(int,float)) else ""
    st.markdown(f'<div class="ac-meta">{name} &middot; {duration:.0f} sec{elapsed_label}</div>', unsafe_allow_html=True)
    report_version = str(meta.get("analyzer_version") or "unknown / earlier version")
    st.markdown(f'<div class="ac-analysis-build">Analyzed with engine: {html.escape(report_version)} · Current engine: {html.escape(ANALYZER_VERSION)}</div>', unsafe_allow_html=True)
    if report_version != ANALYZER_VERSION:
        st.warning(f'This report was created by an older or unverified analyzer. Please upload the recording again using engine v{ANALYZER_VERSION}.')
    if meta.get("analysis_mode"):
        st.caption(f'{meta["analysis_mode"].title()} analysis · {meta.get("analyzed_seconds",0):.1f} s detailed coverage · {meta.get("rotation_coverage_seconds",meta.get("analyzed_seconds",0)):.1f} s rotation coverage · {meta.get("full_scan_seconds",0):.1f} s fingerprint screening')
    publish_controls(report,publishing_config)
    for sec in result_sections(report):
        st.markdown(f'<div class="ac-heading">{html.escape(sec["title"])}</div>',unsafe_allow_html=True)
        st.markdown(sec['html'],unsafe_allow_html=True)
        if sec['title']=='Other findings':
            provenance_compare_controls(recording_provenance_code(report))
    st.markdown('<div class="ac-foot">Source assessments are estimates based on measured audio properties. Multiple origins may be supported; evidence weights are not probabilities.</div>',
                unsafe_allow_html=True)
