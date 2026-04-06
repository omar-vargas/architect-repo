"""Shared utility functions."""

import hashlib
import json
from typing import Any


def hash_dict(data: dict[str, Any]) -> str:
    """
    Generate consistent hash from dictionary.
    
    Args:
        data: Dictionary to hash
        
    Returns:
        SHA-256 hash hex string (first 16 characters)
    """
    json_str = json.dumps(data, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(json_str.encode()).hexdigest()[:16]


def truncate_text(text: str, max_length: int = 1000, suffix: str = "...") -> str:
    """
    Truncate text to maximum length with suffix.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def extract_json_from_text(text: str) -> dict[str, Any] | None:
    """
    Extract JSON from text that may contain additional content.
    
    Tries to find JSON in:
    1. Raw text
    2. Markdown code blocks (```json ... ```)
    3. First/last curly braces
    
    Args:
        text: Text potentially containing JSON
        
    Returns:
        Parsed JSON dictionary or None if not found
    """
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Try markdown code block
    if "```json" in text:
        try:
            json_start = text.index("```json") + 7
            json_end = text.index("```", json_start)
            json_str = text[json_start:json_end].strip()
            return json.loads(json_str)
        except (ValueError, json.JSONDecodeError):
            pass
    
    # Try to find JSON between first { and last }
    try:
        first_brace = text.index("{")
        last_brace = text.rindex("}")
        json_str = text[first_brace:last_brace + 1]
        return json.loads(json_str)
    except (ValueError, json.JSONDecodeError):
        pass
    
    return None


def safe_get(data: dict[str, Any], key_path: str, default: Any = None) -> Any:
    """
    Safely get nested dictionary value using dot notation.
    
    Args:
        data: Dictionary to query
        key_path: Dot-separated path (e.g., "user.address.city")
        default: Default value if key not found
        
    Returns:
        Value at key path or default
        
    Example:
        >>> data = {"user": {"address": {"city": "NYC"}}}
        >>> safe_get(data, "user.address.city")
        'NYC'
        >>> safe_get(data, "user.phone", "N/A")
        'N/A'
    """
    keys = key_path.split(".")
    current = data
    
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    
    return current


def merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """
    Deep merge two dictionaries, with override taking precedence.
    
    Args:
        base: Base dictionary
        override: Override dictionary (takes precedence)
        
    Returns:
        Merged dictionary
    """
    result = base.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    
    return result


def format_hours(hours: float) -> str:
    """
    Format hours into human-readable string.
    
    Args:
        hours: Number of hours
        
    Returns:
        Formatted string (e.g., "1,234.5 hours" or "52.3 weeks")
    """
    if hours < 1:
        return f"{hours:.2f} hours"
    elif hours < 40:
        return f"{hours:.1f} hours"
    elif hours < 160:
        days = hours / 8
        return f"{days:.1f} days ({hours:.0f} hours)"
    else:
        weeks = hours / 40
        return f"{weeks:.1f} weeks ({hours:.0f} hours)"


def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format currency amount.
    
    Args:
        amount: Amount
        currency: Currency code
        
    Returns:
        Formatted string
    """
    if currency == "USD":
        return f"${amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"


def calculate_percentage(part: float, total: float) -> float:
    """
    Calculate percentage with zero-division handling.
    
    Args:
        part: Part value
        total: Total value
        
    Returns:
        Percentage (0-100)
    """
    if total == 0:
        return 0.0
    return (part / total) * 100
