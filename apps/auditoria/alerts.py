from django.core.cache import cache


def register_failed_login(student_id: str) -> int:
    key = f"sec:failed_login:{student_id}"
    failures = cache.get(key, 0) + 1
    cache.set(key, failures, timeout=300)
    return failures


def clear_failed_login(student_id: str) -> None:
    cache.delete(f"sec:failed_login:{student_id}")
