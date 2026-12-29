"""Relevance routing for analyzed tickets."""

def is_out_of_scope(x: dict) -> bool:
    return x["guard"].should_skip_classification
