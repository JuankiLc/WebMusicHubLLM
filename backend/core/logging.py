import logging


def setup_logging() -> None:
    """
    Configura un logging sencillo y útil.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
