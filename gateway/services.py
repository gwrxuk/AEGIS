"""
Service Clients for gRPC communication
"""
import os
from typing import Optional

import grpc
import structlog

logger = structlog.get_logger()


class ServiceClients:
    """Manager for all gRPC service clients"""
    
    def __init__(self):
        self.ingest_url = os.getenv("INGEST_SERVICE_URL", "localhost:50051")
        self.intelligence_url = os.getenv("INTELLIGENCE_SERVICE_URL", "localhost:50052")
        self.programming_url = os.getenv("PROGRAMMING_SERVICE_URL", "localhost:50053")
        self.packaging_url = os.getenv("PACKAGING_SERVICE_URL", "localhost:50054")
        self.distribution_url = os.getenv("DISTRIBUTION_SERVICE_URL", "localhost:50055")
        self.analytics_url = os.getenv("ANALYTICS_SERVICE_URL", "localhost:50056")
        self.knowledge_url = os.getenv("KNOWLEDGE_SERVICE_URL", "localhost:50057")
        
        self._channels = {}
    
    async def connect(self):
        """Establish connections to all services"""
        logger.info("connecting_to_services")
        
        # Create channels (lazy connection)
        self._channels = {
            "ingest": grpc.aio.insecure_channel(self.ingest_url),
            "intelligence": grpc.aio.insecure_channel(self.intelligence_url),
            "programming": grpc.aio.insecure_channel(self.programming_url),
            "packaging": grpc.aio.insecure_channel(self.packaging_url),
            "distribution": grpc.aio.insecure_channel(self.distribution_url),
            "analytics": grpc.aio.insecure_channel(self.analytics_url),
            "knowledge": grpc.aio.insecure_channel(self.knowledge_url),
        }
        
        logger.info("service_channels_created")
    
    async def close(self):
        """Close all connections"""
        for name, channel in self._channels.items():
            await channel.close()
            logger.info("channel_closed", service=name)
    
    def get_channel(self, service: str) -> Optional[grpc.aio.Channel]:
        """Get a specific service channel"""
        return self._channels.get(service)
    
    @property
    def ingest_channel(self):
        return self._channels.get("ingest")
    
    @property
    def intelligence_channel(self):
        return self._channels.get("intelligence")
    
    @property
    def programming_channel(self):
        return self._channels.get("programming")
    
    @property
    def packaging_channel(self):
        return self._channels.get("packaging")
    
    @property
    def distribution_channel(self):
        return self._channels.get("distribution")
    
    @property
    def analytics_channel(self):
        return self._channels.get("analytics")
    
    @property
    def knowledge_channel(self):
        return self._channels.get("knowledge")

