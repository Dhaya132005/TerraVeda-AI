"""Abstract repository contract decoupling business services from storage backends."""

from abc import ABC, abstractmethod


class BaseRepository(ABC):
    """Interface implemented by JsonRepository (early stages) and MySQLRepository (final stage)."""

    @abstractmethod
    def create_farmer(self, farmer_data: dict) -> dict:
        """Persist a new farmer account and return the stored record."""

    @abstractmethod
    def get_farmer_by_email(self, email: str) -> dict | None:
        """Retrieve a farmer record by normalized email address, or None if not found."""

    @abstractmethod
    def get_farmer_by_id(self, farmer_id: str) -> dict | None:
        """Retrieve a farmer record by unique identifier, or None if not found."""

    @abstractmethod
    def update_farmer(self, farmer_id: str, updates: dict) -> dict | None:
        """Apply partial updates to an existing farmer record and return the updated record."""

    @abstractmethod
    def save_prediction(self, prediction_data: dict) -> dict:
        """Persist a crop recommendation prediction record and return it."""

    @abstractmethod
    def get_prediction_by_id(self, prediction_id: str) -> dict | None:
        """Retrieve a single prediction record by ID, or None if not found."""

    @abstractmethod
    def list_predictions_by_farmer(self, farmer_id: str) -> list[dict]:
        """List all predictions belonging to a farmer, ordered newest-first."""
