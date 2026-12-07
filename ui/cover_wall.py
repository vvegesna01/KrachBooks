"""
ui/cover_wall.py — Responsive Book Cover Shelf with Deep-Dive Panel.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.book_api import get_book_info
from utils.gsheet_ops import get_books_lookup

from ._shared import THEME, plot_layout, stat_card, section


@st.cache_data(ttl=3600)
def _load_shelf_metadata(books_tuple: tuple[str, ...]) -> dict[str, dict]:
    """Cache API lookup results to prevent performance bottlenecks on re-renders."""
    lookup = get_books_lookup()
    meta_cache = {}
    for book in books_tuple:
        key = book.strip().lower()
        entry = lookup.get(key, {})
        meta = get_book_info(book, isbn=entry.get("isbn", ""))
        meta_cache[book] = meta or {}
    return meta_cache


def inject_bookshelf_styles():
    """Inject responsive CSS Grid & custom styling for the virtual bookshelf."""
    st.markdown(
        """
        <style>
        /* Responsive CSS Grid for Shelf Items */
        .shelf-container {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
            gap: 16px 12px;
            padding: 10px 10px 0 10px;
            align-items: end;
        }

        /* Responsive adjustments for desktop */
        @media (min-width: 768px) {
            .shelf-container {
                grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
                gap: 24px 20px;
            }
        }

        /* Book Cover Card styling */
        .shelf-item {
            display: flex;
            flex-direction: column;
            align-items: center;
            position: relative;
            transition: transform 0.2s ease, filter 0.2s ease;
            cursor: pointer;
        }

        .shelf-item:hover {
            transform: translateY(-6px);
        }

        .shelf-item img {
            width: 100%;
            height: auto;
            aspect-ratio: 2 / 3;
            object-fit: cover;
            border-radius: 3px 6px 6px 3px;
            box-shadow: 3px 4px 10px rgba(0, 0, 0, 0.35), -2px 0 4px rgba(255, 255, 255, 0.1) inset;
        }

        .shelf-item-selected img {
            outline: 3px solid #E2B350;
            outline-offset: 2px;
            transform: translateY(-4px);
        }

        /* Fallback Placeholder when Cover URL is missing */
        .shelf-placeholder {
            width: 100%;
            aspect-ratio: 2 / 3;
            background: linear-gradient(135deg, #2c3e50, #4ca1af);
            color: #ffffff;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 8px;
            text-align: center;
            font-size: 0.8rem;
            font-weight: 600;
            border-radius: 3px 6px 6px 3px;
            box-shadow: 2px 4px 8px rgba(0, 0, 0, 0.25);
        }

        /* Skewed Wooden Plank Divider */
        .wood-plank {
            width: 100%;
            height: 14px;
            background: linear-gradient(180deg, #8B5A2B 0%, #5C3A1E 100%);
            border-radius: 2px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.2);
            margin-bottom: 28px;
            position: relative;
        }

        .wood-plank::after {
            content: '';
            position: absolute;
            bottom: -6px;
            left: 2%;
            width: 96%;
            height: 6px;
            background: rgba(0, 0, 0, 0.3);
            filter: blur(3px);
            border-radius: 50%;
        }

        /* Quick-select Streamlit button alignment under covers */
        div[data-testid="stHorizontalBlock"] > div {
            min-width: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_cover_wall(checkins_df: pd.DataFrame, key_prefix: str = "wall"):
    inject_bookshelf_styles()

    section("📚", "Book Cover Wall")
    st.markdown(
        '<p class="page-intro-sm">Select a cover to view detailed statistics and reader reviews.</p>',
        unsafe_allow_html=True,
    )

    if checkins_df.empty or "BookTitle" not in checkins_df.columns:
        st.info("No books logged yet.")
        return

    if "selected_book" not in st.session_state:
        st.session_state.selected_book = None

    books = checkins_df["BookTitle"].dropna().unique()
    meta_cache = _load_shelf_metadata(tuple(books))

    # Adaptive columns depending on device width (Streamlit handles row breaks dynamically)
    COLS = 5 if st.session_state.get("is_desktop", True) else 3

    for row_start in range(0, len(books), COLS):
        row_books = books[row_start : row_start + COLS]

        # 1. Render Books Shelf Visual Row
        covers_html = []
        for book in row_books:
            meta = meta_cache.get(book, {})
            cover_url = meta.get("cover_url")
            is_selected = st.session_state.selected_book == book
            selected_cls = " shelf-item-selected" if is_selected else ""

            if cover_url:
                img_content = f'<img src="{cover_url}" alt="{book}" loading="lazy"/>'
            else:
                img_content = f'<div class="shelf-placeholder">{book}</div>'

            covers_html.append(
                f'<div class="shelf-item{selected_cls}">{img_content}</div>'
            )

        st.markdown(
            f'<div class="shelf-container">{"".join(covers_html)}</div>'
            f'<div class="wood-plank"></div>',
            unsafe_allow_html=True,
        )

        # 2. Render Action Buttons right below the plank
        cols = st.columns(len(row_books))
        for i, book in enumerate(row_books):
            is_selected = st.session_state.selected_book == book
            with cols[i]:
                btn_label = "✓ Active" if is_selected else "View"
                if st.button(
                    btn_label,
                    key=f"{key_prefix}_btn_{row_start}_{i}",
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                ):
                    st.session_state.selected_book = None if is_selected else book
                    st.rerun()

    # ── Deep Dive Panel ───────────────────────────────────────────────────────
    selected = st.session_state.selected_book
    if selected and not checkins_df.empty:
        book_df = checkins_df[checkins_df["BookTitle"] == selected].copy()
        if book_df.empty:
            return

        meta = meta_cache.get(selected, {})
        author = meta.get("author", "")

        st.markdown("---")
        section("🔍", selected)

        cover_col, info_col = st.columns([1, 3] if st.session_state.get("is_desktop", True) else [1, 2])
        with cover_col:
            if meta.get("cover_url"):
                st.image(meta["cover_url"], use_container_width=True)
            else:
                st.markdown(f'<div class="shelf-placeholder">{selected}</div>', unsafe_allow_html=True)
                
        with info_col:
            st.markdown(f"### {selected}")
            if author:
                st.caption(f"by **{author}**")

            n_total = len(book_df)
            n_finished = (
                int((book_df["Finished"].str.lower() == "yes").sum())
                if "Finished" in book_df.columns
                else 0
            )
            ratings = (
                pd.to_numeric(book_df["Rating"].dropna(), errors="coerce").dropna()
                if "Rating" in book_df.columns
                else pd.Series(dtype=float)
            )
            avg_rating = ratings.mean() if not ratings.empty else None
            avg_str = f"{avg_rating:.1f} ⭐" if avg_rating else "—"
            pct = round(n_finished / n_total * 100) if n_total else 0

            c1, c2, c3, c4 = st.columns(2 if not st.session_state.get("is_desktop", True) else 4)
            with c1: stat_card(n_total, "Responses")
            with c2: stat_card(n_finished, "Finished")
            with c3: stat_card(f"{pct}%", "Completion")
            with c4: stat_card(avg_str, "Avg Rating")

        st.markdown("<br>", unsafe_allow_html=True)

        # Charts Stack vertically on Mobile, side-by-side on Desktop
        chart_l, chart_r = st.columns([1, 1])
        with chart_l:
            if not ratings.empty:
                fig_hist = px.histogram(
                    ratings,
                    x=ratings,
                    nbins=5,
                    title="Rating Distribution",
                    color_discrete_sequence=[THEME["accent"]],
                )
                fig_hist.update_layout(**plot_layout(xaxis_title="Rating", yaxis_title="Count"))
                st.plotly_chart(fig_hist, use_container_width=True)

        with chart_r:
            if "Format" in book_df.columns:
                fmt_counts = book_df["Format"].value_counts().reset_index()
                fmt_counts.columns = ["Format", "Count"]
                fig_fmt = px.pie(
                    fmt_counts,
                    names="Format",
                    values="Count",
                    title="Format Breakdown",
                    color_discrete_sequence=THEME["palette"],
                )
                fig_fmt.update_layout(**plot_layout())
                st.plotly_chart(fig_fmt, use_container_width=True)

        section("👥", "Member Responses")
        show_cols = [
            c for c in ["Name", "Finished", "DaysToRead", "Format", "Rating"] if c in book_df.columns
        ]
        st.dataframe(
            book_df[show_cols].reset_index(drop=True),
            use_container_width=True,
            hide_index=True,
        )

        if "Quote" in book_df.columns:
            quotes = book_df[["Name", "Quote"]].dropna(subset=["Quote"])
            quotes = quotes[~quotes["Quote"].str.strip().str.lower().isin(["", "nan", "none"])]
            if not quotes.empty:
                section("💬", "Quotes & Reviews")
                for _, row in quotes.iterrows():
                    quote = str(row["Quote"]).strip()
                    name = str(row["Name"]).strip()
                    if quote:
                        st.markdown(
                            f'<div class="quote-card">"{quote}"'
                            f'<br><small class="quote-attr">— {name}</small></div>',
                            unsafe_allow_html=True,
                        )