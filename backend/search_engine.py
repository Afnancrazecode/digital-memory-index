"""
Digital Memory Index — Natural Language Search Engine
Full-text search across all tracked data using Whoosh.
"""

import os
import logging
import re
from datetime import datetime, timedelta

from whoosh import index
from whoosh.fields import Schema, TEXT, ID, STORED, DATETIME
from whoosh.qparser import MultifieldParser, OrGroup
from whoosh.writing import AsyncWriter
from whoosh import scoring

logger = logging.getLogger(__name__)

INDEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'search_index')

# Schema for the search index
MEMORY_SCHEMA = Schema(
    doc_id=ID(stored=True, unique=True),
    event_type=ID(stored=True),
    title=TEXT(stored=True),
    content=TEXT(stored=True),
    detail=STORED,
    timestamp=ID(stored=True),
)

# Time expressions for natural language queries
TIME_EXPRESSIONS = {
    'today': lambda: datetime.now().strftime('%Y-%m-%d'),
    'yesterday': lambda: (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'),
    'last night': lambda: (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'),
    'this morning': lambda: datetime.now().strftime('%Y-%m-%d'),
    'this week': lambda: (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
    'last week': lambda: (datetime.now() - timedelta(days=14)).strftime('%Y-%m-%d'),
}

# Stop words to remove from queries
STOP_WORDS = {'that', 'the', 'a', 'an', 'i', 'my', 'me', 'about', 'was', 'were', 'been',
              'what', 'which', 'who', 'whom', 'this', 'those', 'these', 'am', 'is', 'are',
              'be', 'has', 'have', 'had', 'do', 'does', 'did', 'some', 'any', 'in', 'on',
              'at', 'by', 'for', 'with', 'to', 'from', 'of', 'and', 'or', 'not', 'but'}


class SearchEngine:
    """Full-text search engine using Whoosh."""

    def __init__(self, db):
        self.db = db
        os.makedirs(INDEX_DIR, exist_ok=True)
        self._ensure_index()

    def _ensure_index(self):
        """Create or open the Whoosh index."""
        if index.exists_in(INDEX_DIR):
            self.ix = index.open_dir(INDEX_DIR)
        else:
            self.ix = index.create_in(INDEX_DIR, MEMORY_SCHEMA)

    def rebuild_index(self):
        """Rebuild the entire search index from database."""
        logger.info("Rebuilding search index...")
        self.ix = index.create_in(INDEX_DIR, MEMORY_SCHEMA)
        events = self.db.get_all_events_for_indexing()

        writer = self.ix.writer()
        for event in events:
            writer.add_document(
                doc_id=str(event['id']),
                event_type=event['type'],
                title=event.get('title', ''),
                content=event.get('content', ''),
                detail=event.get('detail', ''),
                timestamp=event.get('timestamp', ''),
            )
        writer.commit()
        logger.info(f"Search index rebuilt with {len(events)} documents")

    def add_to_index(self, doc_id, event_type, title, content, detail='', timestamp=''):
        """Add a single document to the search index."""
        try:
            writer = AsyncWriter(self.ix)
            writer.add_document(
                doc_id=str(doc_id),
                event_type=event_type,
                title=title or '',
                content=content or '',
                detail=detail or '',
                timestamp=timestamp or '',
            )
            writer.commit()
        except Exception as e:
            logger.error(f"Error adding to index: {e}")

    def _parse_natural_query(self, query_text):
        """Parse natural language query into search terms and time filters."""
        original = query_text.lower().strip()
        time_filter = None

        # Extract time expressions
        for expr, date_fn in TIME_EXPRESSIONS.items():
            if expr in original:
                time_filter = date_fn()
                original = original.replace(expr, '').strip()
                break

        # Remove stop words
        words = original.split()
        keywords = [w for w in words if w.lower() not in STOP_WORDS and len(w) > 1]

        return ' '.join(keywords), time_filter

    def search(self, query_text, limit=50):
        """Search across all indexed data using natural language query."""
        if not query_text or not query_text.strip():
            return []

        search_terms, time_filter = self._parse_natural_query(query_text)

        if not search_terms:
            return []

        results = []

        try:
            with self.ix.searcher(weighting=scoring.BM25F()) as searcher:
                parser = MultifieldParser(
                    ['title', 'content'],
                    schema=self.ix.schema,
                    group=OrGroup
                )
                query = parser.parse(search_terms)
                hits = searcher.search(query, limit=limit)

                for hit in hits:
                    timestamp = hit.get('timestamp', '')

                    # Apply time filter
                    if time_filter and timestamp:
                        if not timestamp.startswith(time_filter):
                            # Check if it's in the range (for 'this week' etc)
                            try:
                                event_date = datetime.fromisoformat(timestamp).strftime('%Y-%m-%d')
                                if event_date < time_filter:
                                    continue
                            except (ValueError, TypeError):
                                continue

                    content_preview = hit.get('content', '')
                    if len(content_preview) > 200:
                        content_preview = content_preview[:200] + '...'

                    results.append({
                        'id': hit['doc_id'],
                        'type': hit['event_type'],
                        'title': hit['title'],
                        'preview': content_preview,
                        'detail': hit.get('detail', ''),
                        'timestamp': timestamp,
                        'score': hit.score,
                    })

        except Exception as e:
            logger.error(f"Search error: {e}")

        # Sort by score (relevance) with time proximity boost
        now = datetime.now()
        for r in results:
            try:
                event_time = datetime.fromisoformat(r['timestamp'])
                hours_ago = (now - event_time).total_seconds() / 3600
                time_boost = max(0, 1.0 - (hours_ago / 720))  # Decay over 30 days
                r['score'] = r['score'] * (1 + time_boost * 0.3)
            except (ValueError, TypeError):
                pass

        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]
