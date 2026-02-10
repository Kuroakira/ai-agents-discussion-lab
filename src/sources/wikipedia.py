"""Wikipedia knowledge source."""

import wikipediaapi

from src.core.config import SourceConfig
from src.core.state import KnowledgeChunk


class WikipediaSource:
    """Fetch knowledge from Wikipedia."""

    def __init__(self, config: SourceConfig):
        self.config = config
        self._wikis = {
            lang: wikipediaapi.Wikipedia(
                user_agent="AI-Agents-Discussion-Lab/0.1 (Research Project)",
                language=lang,
            )
            for lang in config.languages
        }

    def fetch(self, theme: str) -> list[KnowledgeChunk]:
        """Fetch Wikipedia articles related to the theme."""
        chunks: list[KnowledgeChunk] = []

        for lang, wiki in self._wikis.items():
            page = wiki.page(theme)
            if page.exists():
                content = page.text[: self.config.max_chars_per_article]
                chunks.append(
                    KnowledgeChunk(
                        source=f"wikipedia:{lang}:{theme}",
                        content=content,
                        title=page.title,
                        url=page.fullurl,
                    )
                )

                # Also fetch linked pages for broader context
                for link_title in list(page.links.keys())[: self.config.max_articles - 1]:
                    linked_page = wiki.page(link_title)
                    if linked_page.exists() and len(linked_page.text) > 500:
                        chunks.append(
                            KnowledgeChunk(
                                source=f"wikipedia:{lang}:{link_title}",
                                content=linked_page.text[: self.config.max_chars_per_article // 2],
                                title=linked_page.title,
                                url=linked_page.fullurl,
                            )
                        )
                        if len(chunks) >= self.config.max_articles * len(self.config.languages):
                            break

        return chunks

    def summarize_for_context(self, chunks: list[KnowledgeChunk]) -> str:
        """Create a summary of all knowledge chunks for agent context."""
        summaries = []
        for chunk in chunks:
            summary = f"## {chunk.title}\nSource: {chunk.source}\n\n{chunk.content[:2000]}..."
            summaries.append(summary)
        return "\n\n---\n\n".join(summaries)
