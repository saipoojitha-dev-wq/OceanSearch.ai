"""Application dependency container wiring singletons cleanly."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from backend.config import Settings, get_settings
from backend.database.db import init_database
from backend.database.repository import OceanRepository
from backend.services.assistant_service import MarineAssistantService
from backend.services.bioclip_classifier import BioClipClassifier
from backend.services.file_manager import FileManager
from backend.services.fishbase_service import FishBaseAndMediaService
from backend.services.http_cache import CachedHttpClient
from backend.services.image_analyzer import ImageAnalyzerService
from backend.services.iucn_service import IUCNService
from backend.services.model_manager import ModelManager
from backend.services.obis_service import ObisService
from backend.services.report_service import ReportService
from backend.services.species_service import SpeciesService
from backend.services.video_analyzer import VideoAnalyzerService
from backend.services.worms_service import WormsService


@dataclass
class ServiceContainer:
    """Holds shared backend service instances."""

    settings: Settings
    repository: OceanRepository
    file_manager: FileManager
    model_manager: ModelManager
    bioclip_classifier: BioClipClassifier
    image_analyzer: ImageAnalyzerService
    video_analyzer: VideoAnalyzerService
    http_client: CachedHttpClient
    worms_service: WormsService
    obis_service: ObisService
    fishbase_service: FishBaseAndMediaService
    iucn_service: IUCNService
    species_service: SpeciesService
    assistant_service: MarineAssistantService
    report_service: ReportService


@lru_cache(maxsize=1)
def get_container() -> ServiceContainer:
    """Initialize database and build shared service singletons."""
    settings = get_settings()
    init_database(settings.database_path)
    repository = OceanRepository(settings.database_path)
    file_manager = FileManager(settings)
    model_manager = ModelManager(settings)
    bioclip_classifier = BioClipClassifier()
    image_analyzer = ImageAnalyzerService(
        settings=settings,
        repository=repository,
        file_manager=file_manager,
        model_manager=model_manager,
        bioclip_classifier=bioclip_classifier,
    )
    video_analyzer = VideoAnalyzerService(
        settings=settings,
        repository=repository,
        file_manager=file_manager,
        model_manager=model_manager,
    )
    http_client = CachedHttpClient(settings=settings, repository=repository)
    worms_service = WormsService(http=http_client)
    obis_service = ObisService(http=http_client)
    fishbase_service = FishBaseAndMediaService(settings=settings, http=http_client)
    iucn_service = IUCNService(settings=settings, http=http_client)
    species_service = SpeciesService(
        worms=worms_service,
        obis=obis_service,
        fishbase_media=fishbase_service,
        iucn=iucn_service,
    )
    assistant_service = MarineAssistantService(
        settings=settings,
        repository=repository,
        file_manager=file_manager,
        species_service=species_service,
    )
    report_service = ReportService(settings=settings, file_manager=file_manager)
    return ServiceContainer(
        settings=settings,
        repository=repository,
        file_manager=file_manager,
        model_manager=model_manager,
        bioclip_classifier=bioclip_classifier,
        image_analyzer=image_analyzer,
        video_analyzer=video_analyzer,
        http_client=http_client,
        worms_service=worms_service,
        obis_service=obis_service,
        fishbase_service=fishbase_service,
        iucn_service=iucn_service,
        species_service=species_service,
        assistant_service=assistant_service,
        report_service=report_service,
    )
