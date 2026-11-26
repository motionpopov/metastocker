"""Link to adjacent tasks in editorial reading lists and match newly planned topics."""
from collections import Counter
import math
import re


def topic_terms(text):
    common = {'stock', 'metadata', 'how', 'what', 'for', 'the', 'and', 'with', 'your', 'guide',
              'photographer', 'before', 'after', 'from', 'does', 'can', 'should', 'into', 'when'}
    return {word for word in re.findall(r'[a-z0-9]+', text.lower()) if len(word) > 2 and word not in common}


def related_guides(posts, paths, topics):
    available = {post['slug']: post for post in posts}
    terms = {slug: topic_terms(slug + ' ' + topics[slug]['intent']) for slug in available}
    counts = Counter(term for vocabulary in terms.values() for term in vocabulary)
    neighbours = {slug: {} for slug in available}
    for path in paths:
        published = [slug for slug in path if slug in available]
        for index, slug in enumerate(published):
            for other_index, other in enumerate(published):
                if other != slug:
                    distance = abs(other_index - index)
                    neighbours[slug][other] = min(distance, neighbours[slug].get(other, distance))

    result = {}
    for slug, vocabulary in terms.items():
        matches = []
        for other, other_terms in terms.items():
            if other == slug:
                continue
            shared = vocabulary & other_terms
            score = sum(math.log(1 + len(posts) / counts[word]) for word in sorted(shared))
            distance = neighbours[slug].get(other)
            if distance is not None or score >= 4:
                matches.append((distance or len(posts) + 1, -score, other))
        result[slug] = [available[other] for _, _, other in sorted(matches)[:3]]
    return result
