"""Evidence rules for the existing deterministic Advanced SQL questions."""

import re

_NEAR = r"[^.!?;\n]{0,65}?"
_CUSTOMER = r"(?:\w+\.)?customer(?:_id|\s+id)?"
_DATE = r"(?:\w+\.)?(?:created_at|ordered_at|order(?:_date|\s+date))"
_ORDERING = r"(?:order\s+by\s+\w|sort(?:s|ed|ing)?\b|newest\s+(?:first|to\s+oldest)|oldest\s+(?:first|to\s+newest))"
_RANKING = (
    r"(?:rank(?:s|ed|ing)?\b|(?:assign|give)(?:s|ing)?\s+"
    r"(?:each\s+(?:order|row)\s+)?(?:a\s+|(?:consecutive|sequential)\s+)?(?:numbers?|positions?)\b)"
)
_PER_CUSTOMER = r"(?:for|within)\s+(?:each|every)\s+customer\b"
_RANK_WINDOW = r"(?:row_number|dense_rank|rank)\s*\(\s*\)\s+over\s*\("
_TIED_RANK_WINDOW = r"(?:dense_rank|rank)\s*\(\s*\)\s+over\s*\("
_NEGATION = re.compile(
    r"\b(?:not(?!\s+only\b)|never|cannot|(?:can|do|does|did|would|should|is|are)n['\u2019]t)\b",
    re.IGNORECASE,
)
_CLAUSE_BREAK = re.compile(r"[.!?;\n]|\b(?:but|whereas|instead|while)\b", re.IGNORECASE)

_GROUP_SUMMARY = (
    "Grouping combines multiple rows into one result per group",
    rf"\b(?:group\s+by|grouping\b){_NEAR}"
    rf"\b(?:aggregat\w*|combin\w*|collaps\w*|summari[sz]\w*|reduc\w*|return\w*|produc\w*)"
    rf"{_NEAR}\b(?:one|a single)\s+(?:summary\s+)?(?:row|result|record)\b"
    rf"{_NEAR}\b(?:per|for\s+(?:each|every|that))\s+(?:group|customer)\b",
    rf"\bgroup\s+by{_NEAR}\b(?:aggregat\w*|combin\w*|collaps\w*|summari[sz]\w*)"
    rf"{_NEAR}\bcustomer['\u2019]s\s+orders{_NEAR}\b(?:one|a single)\s+(?:summary\s+)?row\b",
    rf"\bselect\s+{_CUSTOMER}\s*,\s*(?:count|sum|avg|min|max)\s*\([^)]*\)"
    rf"{_NEAR}\bgroup\s+by\s+{_CUSTOMER}\b",
)
_WINDOW_ROWS = (
    "Window calculations keep the original rows",
    rf"\b(?:window\s+(?:functions?|calculations?)|windows)\s+"
    rf"(?:still\s+)?(?:retain\w*|preserv\w*|keep\w*|leave\w*){_NEAR}"
    r"\b(?:(?:each|every|all(?:\s+the)?)\s+(?:original\s+)?(?:rows?|orders?|records?)"
    r"|(?:the\s+)?original\s+(?:rows|orders|records))\b",
    rf"\b(?:window\s+(?:functions?|calculations?)|windows)\s+(?:add\w*|comput\w*)"
    rf"{_NEAR}\b(?:to|for|on)\s+(?:each|every)\s+(?:row|order|record)\b",
    r"\b(?:window\s+(?:functions?|calculations?)|windows)\s+"
    r"(?P<correct_negation>do(?:es)?\s+not|do(?:es)?n['\u2019]t)\s+"
    r"(?:collapse|remove|merge)\s+(?:the\s+)?(?:original\s+)?(?:rows|orders|records)\b",
)
_CUSTOMER_PARTITION = (
    "Rank orders independently within each customer",
    rf"\bover\s*\(\s*partition\s+by\s+{_CUSTOMER}\b",
    rf"\bpartition\s+(?:the\s+orders\s+)?by\s+{_CUSTOMER}\b",
    rf"\b{_PER_CUSTOMER}{_NEAR}\b(?:{_ORDERING}|{_RANKING})",
    rf"\b(?:{_ORDERING}|{_RANKING}|start(?:s|ing)?\s+over){_NEAR}\b{_PER_CUSTOMER}",
    rf"\b(?:restart|reset|start\s+over)(?:s|ing)?{_NEAR}\b(?:next|each|every)\s+customer\b",
)
_ORDERED_RANKING = (
    "Assign ranks based on the order of the rows",
    rf"\b{_RANK_WINDOW}[^)]{{0,120}}?\border\s+by\s+\w[^)]{{0,65}}\)",
    rf"\b{_ORDERING}{_NEAR}\b{_RANKING}",
    rf"\b{_RANKING}{_NEAR}\b(?:by\s+(?:the\s+)?(?:order\s+)?date|{_ORDERING})",
)
_NEWEST_FIRST = (
    "Sort by order date with the newest orders first",
    rf"\border\s+by\s+{_DATE}\s+desc\b",
    r"\b(?:newest|latest|most recent)\s+(?:orders?\s+)?first\b",
    r"\b(?:from\s+)?newest\s+to\s+oldest\b",
    rf"\b(?:sort|order)\w*{_NEAR}\b{_DATE}{_NEAR}\bdescending\b",
)
_KEEP_TIES = (
    "Give orders with the same date the same rank",
    rf"\b{_TIED_RANK_WINDOW}[^)]{{0,120}}?\border\s+by\s+{_DATE}(?:\s+(?:desc|asc))?\s*\)",
    rf"\b(?:same|equal|tied)\s+(?:order\s+)?(?:dates?|timestamps?){_NEAR}"
    r"\b(?:same|equal)\s+(?:rank|position)\b",
    rf"\b(?:same|equal)\s+(?:rank|position){_NEAR}\b(?:same|equal|tied)\s+(?:order\s+)?(?:dates?|timestamps?)\b",
)
_TOP_TWO = (
    "Filter the ranked result to the top two",
    r"\b(?:where|qualify)\s+(?:\w+\.)?(?:\w*rank\w*|rnk|r)\s*(?:<=\s*2|<\s*3)\b",
    rf"\b(?:keep|select|return|filter\s+to|take)\w*{_NEAR}"
    r"\b(?:top|first|best)\s+(?:two|2)\s+(?:ranks?|positions?|orders?)\b",
)
_WINDOW_ORDER = (
    "Choose the row ordering inside the window",
    rf"\bover\s*\([^)]{{0,120}}?\border\s+by\s+(?:{_DATE}|\w+)",
    rf"\b(?:sort|order)\w*{_NEAR}\b(?:{_DATE}|newest|oldest|timestamp)\b",
)

_INDEX = r"(?:composite|multicolumn|multi.column|compound)\s+index"
_INDEX_COLUMNS = rf"(?:{_CUSTOMER}\s*,\s*{_DATE}|{_CUSTOMER}\s+(?:then|followed by)\s+{_DATE})"
_COMPOSITE_INDEX = (
    "Propose a composite index over both query columns",
    rf"\b{_INDEX}\b",
    rf"\bindex\b{_NEAR}{_INDEX_COLUMNS}\b",
)
_INDEX_CUSTOMER = (
    "Put the filtered customer ID first in the index",
    rf"\bindex\b{_NEAR}{_INDEX_COLUMNS}\b",
    rf"\b{_CUSTOMER}\s+first\b",
    rf"\b(?:first|lead(?:ing)?)\s+(?:index\s+)?(?:column|key){_NEAR}\b{_CUSTOMER}\b",
)
_INDEX_DATE = (
    "Put the order date after customer ID to support sorting",
    rf"\bindex\b{_NEAR}{_INDEX_COLUMNS}\b",
    rf"\b{_DATE}\s+(?:second|next)\b",
    rf"\b(?:second|next)\s+(?:index\s+)?(?:column|key){_NEAR}\b{_DATE}\b",
)
_MEASURE_INDEX = (
    "Check the query plan or compare performance before and after",
    r"\bexplain\s+analy[sz]e\b",
    rf"\b(?:check|inspect|compare|review|look\s+at)\w*{_NEAR}\b(?:query|execution)\s+plans?\b",
    rf"\b(?:benchmark|compare|measure|time)\w*{_NEAR}"
    r"\b(?:before\s+and\s+after|with\s+and\s+without\s+(?:the\s+)?index)\b",
)

# These are the first reference concepts already persisted with active SQL questions.
_RUBRICS = {
    "aggregate": (_GROUP_SUMMARY, _WINDOW_ROWS, _CUSTOMER_PARTITION, _ORDERED_RANKING),
    "partition by": (_CUSTOMER_PARTITION, _NEWEST_FIRST, _KEEP_TIES, _TOP_TWO),
    "index": (_COMPOSITE_INDEX, _INDEX_CUSTOMER, _INDEX_DATE, _MEASURE_INDEX),
    "partition": (
        (
            "Partitioning separates rows into independent groups",
            rf"\bpartition(?:\s+by|ing)\s+(?:splits|groups|separates|divides)\b{_NEAR}"
            r"\b(?:groups?|separately|independently|within)\b",
            rf"\b(?:split|group|separate|divide)\w*{_NEAR}\b(?:by\s+{_CUSTOMER}|{_PER_CUSTOMER})\b",
            rf"\bover\s*\(\s*partition\s+by\s+{_CUSTOMER}\b",
        ),
        _CUSTOMER_PARTITION,
        _WINDOW_ORDER,
        _ORDERED_RANKING,
    ),
}


def _find_quote(answer, patterns):
    for pattern in patterns:
        for match in re.finditer(pattern, answer, re.IGNORECASE):
            prefix = _CLAUSE_BREAK.split(answer[:match.start()])[-1]
            claim = match.group()
            allowed_negation = match.groupdict().get("correct_negation")
            negation_check = claim.replace(allowed_negation, "", 1) if allowed_negation else claim
            if not _NEGATION.search(prefix + negation_check):
                return claim
    return None


def grade(question, answer):
    """Grade supported SQL questions and attach the evidence for each concept."""
    groups = question["concepts"]
    if question.get("topic") != "Advanced SQL" or not groups or not groups[0]:
        return None
    rubric = _RUBRICS.get(groups[0][0])
    if rubric is None:
        return None

    evidence = []
    missing = []
    for concept, *patterns in rubric:
        quote = _find_quote(answer, patterns)
        if quote:
            evidence.append({"concept": concept, "quote": quote})
        else:
            missing.append(concept)
    accuracy = round(100 * len(evidence) / len(rubric))
    words = len(answer.split()) if evidence else 0
    # The last two concepts in each rubric cover applying the explanation.
    applied = sum(concept not in missing for concept, *_ in rubric[-2:])
    return {
        "accuracy": accuracy,
        "completeness": min(100, round(accuracy * 0.8) + min(20, words)),
        "problem_solving": 50 * applied,
        "communication": min(100, words * 3),
        "feedback": (
            "You demonstrated all the expected SQL concepts."
            if not missing
            else "Explain the SQL behavior and support it with a concrete example."
        ),
        "misconception": "",
        "source": "Deterministic SQL evidence",
        "concept_evidence": evidence,
        "missing_concepts": missing,
    }
