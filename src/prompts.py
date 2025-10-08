#!/usr/bin/env python3
"""
Diverse prompt sets for LLM benchmarking.
Categorized by length and type to test different workload patterns.
"""

import random

PROMPT_SETS = {
    "short_technical": [
        "Explain CAP theorem in 50 words.",
        "What is eventual consistency?",
        "Define idempotency for APIs.",
        "Explain the actor model.",
        "What is consensus in distributed systems?",
        "Define a race condition.",
        "What is a deadlock?",
        "Explain load balancing.",
        "What is service discovery?",
        "Define horizontal scaling.",
    ],
    "medium_technical": [
        "In ~120 tokens, explain eventual consistency to an SRE.",
        "Describe the differences between Raft and Paxos consensus algorithms.",
        "Explain how gossip protocols work in distributed systems.",
        "What are the tradeoffs between strong and eventual consistency?",
        "Describe the two-phase commit protocol and its limitations.",
        "Explain how consistent hashing works in distributed caching systems.",
        "What is the difference between optimistic and pessimistic locking?",
        "Describe how vector clocks detect causality in distributed systems.",
        "Explain the role of a reverse proxy in modern web architectures.",
        "What are the key principles of the twelve-factor app methodology?",
    ],
    "long_analytical": [
        "Write a detailed explanation of how vector clocks work in distributed systems. Include examples of conflict detection and resolution.",
        "Explain the design decisions behind Amazon DynamoDB's consistency model. Compare and contrast with traditional RDBMS approaches.",
        "Describe the CAP theorem in detail, including real-world examples of systems that prioritize different aspects of the tradeoff.",
        "Analyze the tradeoffs between microservices and monolithic architectures. Consider development velocity, operational complexity, and failure modes.",
        "Explain how Kubernetes implements container orchestration. Cover scheduling, networking, and storage abstractions.",
    ],
    "code_generation": [
        "Write a Python function that implements exponential backoff for retry logic.",
        "Create a Go program that demonstrates the producer-consumer pattern using channels.",
        "Write a JavaScript async function that fetches data from multiple APIs in parallel with error handling.",
        "Implement a simple rate limiter in Python using the token bucket algorithm.",
        "Write a Python decorator that adds caching with TTL support to any function.",
        "Create a shell script that monitors disk usage and sends alerts when thresholds are exceeded.",
        "Write a SQL query to find the top 10 users by activity in the last 30 days.",
        "Implement a binary search tree in Python with insert, delete, and search operations.",
    ],
    "explanation": [
        "Explain how HTTPS works to a developer who only knows HTTP.",
        "Describe how DNS resolution works from browser to IP address.",
        "Explain the difference between authentication and authorization.",
        "How does a CDN improve website performance?",
        "What happens when you type a URL into a browser and press Enter?",
        "Explain how Git's merge and rebase operations differ.",
        "Describe how OAuth 2.0 authentication flow works.",
        "How do database indexes improve query performance?",
    ],
}


def get_prompts(category, count=10, randomize=True):
    """
    Get prompts from a specific category.

    Args:
        category: One of the PROMPT_SETS keys
        count: Number of prompts to return
        randomize: If True, randomly sample without replacement

    Returns:
        List of prompt strings
    """
    if category not in PROMPT_SETS:
        raise ValueError(f"Unknown category: {category}. Available: {list(PROMPT_SETS.keys())}")

    prompts = PROMPT_SETS[category]

    if count > len(prompts):
        # If requesting more than available, repeat with replacement
        if randomize:
            return random.choices(prompts, k=count)
        else:
            return (prompts * (count // len(prompts) + 1))[:count]

    if randomize:
        return random.sample(prompts, count)
    else:
        return prompts[:count]


def get_mixed_prompts(count=10, categories=None):
    """
    Get a mix of prompts from multiple categories.

    Args:
        count: Total number of prompts to return
        categories: List of categories to mix. If None, uses all categories.

    Returns:
        List of (category, prompt) tuples
    """
    if categories is None:
        categories = list(PROMPT_SETS.keys())

    prompts_per_category = count // len(categories)
    remainder = count % len(categories)

    mixed = []
    for i, category in enumerate(categories):
        n = prompts_per_category + (1 if i < remainder else 0)
        prompts = get_prompts(category, n, randomize=True)
        mixed.extend([(category, p) for p in prompts])

    # Shuffle the mixed prompts
    random.shuffle(mixed)
    return mixed


def get_prompt_stats(prompts):
    """
    Calculate statistics about a set of prompts.

    Args:
        prompts: List of prompt strings

    Returns:
        Dict with statistics
    """
    lengths = [len(p) for p in prompts]
    words = [len(p.split()) for p in prompts]

    return {
        "count": len(prompts),
        "char_length_mean": sum(lengths) / len(lengths),
        "char_length_min": min(lengths),
        "char_length_max": max(lengths),
        "word_count_mean": sum(words) / len(words),
        "word_count_min": min(words),
        "word_count_max": max(words),
    }


if __name__ == "__main__":
    # Demo usage
    print("Available prompt categories:")
    for category, prompts in PROMPT_SETS.items():
        stats = get_prompt_stats(prompts)
        print(f"\n{category}:")
        print(f"  Count: {stats['count']}")
        print(f"  Avg words: {stats['word_count_mean']:.1f}")
        print(f"  Range: {stats['word_count_min']}-{stats['word_count_max']} words")

    print("\n" + "="*60)
    print("Sample: 5 random mixed prompts")
    print("="*60)
    mixed = get_mixed_prompts(5)
    for category, prompt in mixed:
        print(f"\n[{category}]")
        print(f"  {prompt}")
