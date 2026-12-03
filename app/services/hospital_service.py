"""Business service for hospital category listing and detail lookup."""

from typing import Dict, List, Optional

from app.repositories.hospital_repository import HospitalRepository
from app.schemas.hospital import HospitalResponse


class HospitalService:
    """Encapsulates hospital search and department category mapping rules."""

    CATEGORY_KEYWORDS: Dict[str, Optional[str]] = {
        "all": None,
        "nae": "내과",
        "ebin": "이비인후과",
        "kids": "소아과",
        "bone": "정형외과",
    }

    def __init__(self, repository: HospitalRepository) -> None:
        """Initialize the service with a `HospitalRepository` instance."""
        self.repository = repository

    def list_by_category(self, category_key: str) -> List[HospitalResponse]:
        """Return hospitals matching a whitelisted department category key.

        Args:
            category_key: One of `all`, `nae`, `ebin`, `kids`, `bone`.

        Returns:
            List of `HospitalResponse` DTOs.

        Raises:
            ValueError: If `category_key` is not in the supported category whitelist.
        """
        if category_key not in self.CATEGORY_KEYWORDS:
            raise ValueError(f"Unsupported hospital category: {category_key}")

        keyword = self.CATEGORY_KEYWORDS[category_key]
        hospitals = self.repository.find_by_department_keyword(keyword)
        return [HospitalResponse.from_entity(hospital) for hospital in hospitals]

    def find_by_name(self, hospital_name: str) -> List[HospitalResponse]:
        """Return hospital details matching an exact hospital name.

        Args:
            hospital_name: Exact business name (`BIZPLC_NM`).

        Returns:
            List of matching `HospitalResponse` DTOs.
        """
        cleaned_name = hospital_name.strip()
        if not cleaned_name:
            return []
        hospitals = self.repository.find_by_name(cleaned_name)
        return [HospitalResponse.from_entity(hospital) for hospital in hospitals]

    def get_by_id(self, hospital_id: int) -> Optional[HospitalResponse]:
        """Return a single hospital by primary key with region and departments eagerly loaded."""
        hospital = self.repository.find_by_id_eager(hospital_id)
        if hospital is None:
            return None
        return HospitalResponse.from_entity(hospital)
