"""
Digital Memory Index — Auto-Tagging System
Keyword-based classifier that assigns tags to events.
"""

import re
import logging

logger = logging.getLogger(__name__)

# Domain-based classification for browser events
DOMAIN_TAGS = {
    'entertainment': [
        'youtube.com', 'netflix.com', 'twitch.tv', 'spotify.com', 'soundcloud.com',
        'reddit.com', 'imgur.com', '9gag.com', 'tiktok.com', 'disneyplus.com',
        'hulu.com', 'primevideo.com', 'crunchyroll.com',
    ],
    'social_media': [
        'facebook.com', 'twitter.com', 'x.com', 'instagram.com', 'linkedin.com',
        'snapchat.com', 'pinterest.com', 'tumblr.com', 'discord.com', 'whatsapp.com',
        'telegram.org', 'messenger.com',
    ],
    'shopping': [
        'amazon.com', 'amazon.in', 'flipkart.com', 'ebay.com', 'aliexpress.com',
        'etsy.com', 'walmart.com', 'target.com', 'myntra.com', 'ajio.com',
    ],
    'study': [
        'stackoverflow.com', 'github.com', 'gitlab.com', 'medium.com',
        'dev.to', 'geeksforgeeks.org', 'leetcode.com', 'hackerrank.com',
        'coursera.org', 'udemy.com', 'edx.org', 'khanacademy.org',
        'w3schools.com', 'mdn.mozilla.org', 'docs.python.org',
        'scholar.google.com', 'arxiv.org', 'wikipedia.org',
    ],
    'finance': [
        'paypal.com', 'moneycontrol.com', 'zerodha.com', 'groww.in',
        'bankofamerica.com', 'chase.com', 'venmo.com',
    ],
    'project_work': [
        'trello.com', 'notion.so', 'asana.com', 'jira.atlassian.com',
        'figma.com', 'canva.com', 'miro.com', 'slack.com',
        'docs.google.com', 'drive.google.com', 'sheets.google.com',
    ],
}

# Keyword-based classification for text content
KEYWORD_TAGS = {
    'code_error': [
        'error', 'exception', 'traceback', 'syntaxerror', 'typeerror',
        'referenceerror', 'nameerror', 'indexerror', 'keyerror',
        'segfault', 'stack trace', 'undefined', 'null pointer',
        'compilation failed', 'build failed', 'fatal error',
    ],
    'code': [
        'function', 'class', 'import', 'def ', 'const ', 'let ', 'var ',
        'return', 'async', 'await', 'console.log', 'print(', 'printf',
        'int main', '#include', 'package', 'module',
    ],
    'study': [
        'tutorial', 'course', 'lecture', 'assignment', 'homework',
        'exam', 'quiz', 'study', 'learn', 'documentation', 'guide',
        'algorithm', 'data structure', 'notes', 'chapter',
    ],
    'finance': [
        'payment', 'transaction', 'invoice', 'balance', 'credit',
        'debit', 'bank', 'salary', 'tax', 'budget', 'expense',
        'receipt', 'account', 'transfer',
    ],
    'shopping': [
        'order', 'cart', 'checkout', 'delivery', 'shipment',
        'tracking', 'price', 'discount', 'coupon', 'deal',
        'product', 'review', 'wishlist',
    ],
}

# File-type based tags
FILE_TYPE_TAGS = {
    'code': ['py', 'js', 'ts', 'java', 'c', 'cpp', 'h', 'cs', 'go', 'rs', 'rb', 'php', 'swift', 'kt'],
    'study': ['pdf', 'docx', 'doc', 'pptx', 'ppt', 'txt', 'md'],
    'entertainment': ['mp4', 'mp3', 'wav', 'avi', 'mkv', 'flac'],
    'project_work': ['xlsx', 'xls', 'csv', 'json', 'xml', 'yaml', 'yml'],
}


def tag_event(event_type, content='', domain='', file_type='', title=''):
    """
    Assign tags to an event based on its content and metadata.
    Returns a list of tag strings.
    """
    tags = set()
    text = f"{content} {title}".lower()

    if event_type == 'browser' and domain:
        # Domain-based tagging
        for tag, domains in DOMAIN_TAGS.items():
            for d in domains:
                if d in domain.lower():
                    tags.add(tag)
                    break

    if event_type == 'file' and file_type:
        # File-type based tagging
        for tag, types in FILE_TYPE_TAGS.items():
            if file_type.lower() in types:
                tags.add(tag)

    # Keyword-based tagging on text content
    if text.strip():
        for tag, keywords in KEYWORD_TAGS.items():
            for keyword in keywords:
                if keyword.lower() in text:
                    tags.add(tag)
                    break

    # Default tag if nothing matched
    if not tags:
        tags.add('random')

    return list(tags)


class Tagger:
    """Auto-tagging service that processes new events."""

    def __init__(self, db):
        self.db = db

    def tag_file_event(self, event_id, file_name, file_path, file_type, app_name):
        content = f"{file_name} {file_path} {app_name or ''}"
        tags = tag_event('file', content=content, file_type=file_type or '')
        for tag in tags:
            self.db.insert_tag(event_id, 'file', tag)
        return tags

    def tag_clipboard_event(self, event_id, content, category):
        tags = tag_event('clipboard', content=content)
        if category and category != 'random':
            tags.append(category)
        tags = list(set(tags))
        for tag in tags:
            self.db.insert_tag(event_id, 'clipboard', tag)
        return tags

    def tag_browser_event(self, event_id, url, title, domain):
        content = f"{title} {url}"
        tags = tag_event('browser', content=content, domain=domain or '', title=title or '')
        for tag in tags:
            self.db.insert_tag(event_id, 'browser', tag)
        return tags

    def tag_screenshot_event(self, event_id, ocr_text, active_app):
        content = f"{ocr_text or ''} {active_app or ''}"
        tags = tag_event('screenshot', content=content)
        for tag in tags:
            self.db.insert_tag(event_id, 'screenshot', tag)
        return tags
