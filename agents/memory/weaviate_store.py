"""
Agent Memory Store (Weaviate)
=============================
Vector database integration for long-term agent memory.
"""

import json
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any
from loguru import logger

try:
    import weaviate
    from weaviate.classes.init import Auth
    from weaviate.classes.config import Configure, Property, DataType
    from weaviate.classes.query import MetadataQuery
    WEAVIATE_AVAILABLE = True
except ImportError:
    WEAVIATE_AVAILABLE = False
    logger.warning("Weaviate client not installed. Memory features disabled.")


@dataclass
class MemoryEntry:
    """A single memory entry."""
    id: str
    agent_id: str
    agent_type: str
    content: str
    context: Dict[str, Any]
    decision_type: str
    outcome: Optional[str]
    importance: float  # 0-1
    timestamp: datetime
    embedding: Optional[List[float]] = None


class AgentMemoryStore:
    """
    Vector database store for agent memories.
    
    Uses Weaviate for semantic search over past decisions and learnings.
    """
    
    COLLECTION_NAME = "AgentMemory"
    
    def __init__(
        self,
        weaviate_url: str = "http://localhost:8080",
        api_key: Optional[str] = None
    ):
        self.weaviate_url = weaviate_url
        self.client = None
        self.collection = None
        
        if WEAVIATE_AVAILABLE:
            self._connect(api_key)
        else:
            logger.warning("Running without Weaviate - memories will not persist")
    
    def _connect(self, api_key: Optional[str] = None):
        """Connect to Weaviate."""
        try:
            if api_key:
                self.client = weaviate.connect_to_wcs(
                    cluster_url=self.weaviate_url,
                    auth_credentials=Auth.api_key(api_key)
                )
            else:
                self.client = weaviate.connect_to_local(
                    host=self.weaviate_url.replace("http://", "").split(":")[0],
                    port=int(self.weaviate_url.split(":")[-1]) if ":" in self.weaviate_url else 8080
                )
            
            self._ensure_collection()
            logger.info(f"Connected to Weaviate at {self.weaviate_url}")
            
        except Exception as e:
            logger.error(f"Failed to connect to Weaviate: {e}")
            self.client = None
    
    def _ensure_collection(self):
        """Create collection if it doesn't exist."""
        if not self.client:
            return
        
        try:
            if self.client.collections.exists(self.COLLECTION_NAME):
                self.collection = self.client.collections.get(self.COLLECTION_NAME)
            else:
                self.collection = self.client.collections.create(
                    name=self.COLLECTION_NAME,
                    vectorizer_config=Configure.Vectorizer.text2vec_transformers(),
                    properties=[
                        Property(name="agent_id", data_type=DataType.TEXT),
                        Property(name="agent_type", data_type=DataType.TEXT),
                        Property(name="content", data_type=DataType.TEXT),
                        Property(name="context", data_type=DataType.TEXT),
                        Property(name="decision_type", data_type=DataType.TEXT),
                        Property(name="outcome", data_type=DataType.TEXT),
                        Property(name="importance", data_type=DataType.NUMBER),
                        Property(name="timestamp", data_type=DataType.DATE),
                    ]
                )
                logger.info(f"Created Weaviate collection: {self.COLLECTION_NAME}")
                
        except Exception as e:
            logger.error(f"Failed to create collection: {e}")
    
    async def store_memory(self, entry: MemoryEntry) -> bool:
        """Store a memory entry."""
        if not self.collection:
            return False
        
        try:
            data_object = {
                "agent_id": entry.agent_id,
                "agent_type": entry.agent_type,
                "content": entry.content,
                "context": json.dumps(entry.context),
                "decision_type": entry.decision_type,
                "outcome": entry.outcome or "",
                "importance": entry.importance,
                "timestamp": entry.timestamp.isoformat(),
            }
            
            if entry.embedding:
                self.collection.data.insert(
                    properties=data_object,
                    vector=entry.embedding,
                    uuid=entry.id
                )
            else:
                self.collection.data.insert(
                    properties=data_object,
                    uuid=entry.id
                )
            
            logger.debug(f"Stored memory: {entry.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store memory: {e}")
            return False
    
    async def search_memories(
        self,
        query: str,
        agent_id: Optional[str] = None,
        agent_type: Optional[str] = None,
        limit: int = 10,
        min_importance: float = 0.0
    ) -> List[MemoryEntry]:
        """Search memories by semantic similarity."""
        if not self.collection:
            return []
        
        try:
            # Build filters
            filters = []
            if agent_id:
                filters.append(
                    weaviate.classes.query.Filter.by_property("agent_id").equal(agent_id)
                )
            if agent_type:
                filters.append(
                    weaviate.classes.query.Filter.by_property("agent_type").equal(agent_type)
                )
            if min_importance > 0:
                filters.append(
                    weaviate.classes.query.Filter.by_property("importance").greater_than(min_importance)
                )
            
            # Combine filters
            combined_filter = None
            if filters:
                combined_filter = filters[0]
                for f in filters[1:]:
                    combined_filter = combined_filter & f
            
            # Execute search
            results = self.collection.query.near_text(
                query=query,
                limit=limit,
                filters=combined_filter,
                return_metadata=MetadataQuery(distance=True)
            )
            
            # Convert to MemoryEntry objects
            memories = []
            for obj in results.objects:
                memories.append(MemoryEntry(
                    id=str(obj.uuid),
                    agent_id=obj.properties["agent_id"],
                    agent_type=obj.properties["agent_type"],
                    content=obj.properties["content"],
                    context=json.loads(obj.properties["context"]),
                    decision_type=obj.properties["decision_type"],
                    outcome=obj.properties.get("outcome"),
                    importance=obj.properties["importance"],
                    timestamp=datetime.fromisoformat(obj.properties["timestamp"]),
                ))
            
            return memories
            
        except Exception as e:
            logger.error(f"Memory search failed: {e}")
            return []
    
    async def get_agent_memories(
        self,
        agent_id: str,
        limit: int = 100,
        decision_type: Optional[str] = None
    ) -> List[MemoryEntry]:
        """Get all memories for a specific agent."""
        if not self.collection:
            return []
        
        try:
            filters = weaviate.classes.query.Filter.by_property("agent_id").equal(agent_id)
            
            if decision_type:
                filters = filters & weaviate.classes.query.Filter.by_property("decision_type").equal(decision_type)
            
            results = self.collection.query.fetch_objects(
                limit=limit,
                filters=filters,
                sort=weaviate.classes.query.Sort.by_property("timestamp", ascending=False)
            )
            
            memories = []
            for obj in results.objects:
                memories.append(MemoryEntry(
                    id=str(obj.uuid),
                    agent_id=obj.properties["agent_id"],
                    agent_type=obj.properties["agent_type"],
                    content=obj.properties["content"],
                    context=json.loads(obj.properties["context"]),
                    decision_type=obj.properties["decision_type"],
                    outcome=obj.properties.get("outcome"),
                    importance=obj.properties["importance"],
                    timestamp=datetime.fromisoformat(obj.properties["timestamp"]),
                ))
            
            return memories
            
        except Exception as e:
            logger.error(f"Failed to get agent memories: {e}")
            return []
    
    async def get_similar_situations(
        self,
        context: Dict[str, Any],
        agent_type: str,
        limit: int = 5
    ) -> List[MemoryEntry]:
        """Find memories from similar market situations."""
        # Convert context to search query
        query_parts = []
        
        if "market_sentiment" in context:
            query_parts.append(f"market sentiment {context['market_sentiment']}")
        if "volatility" in context:
            vol_level = "high" if context["volatility"] > 0.3 else "low"
            query_parts.append(f"{vol_level} volatility")
        if "gas_price" in context:
            gas_level = "high" if context["gas_price"] > 50 else "normal"
            query_parts.append(f"{gas_level} gas prices")
        
        query = " ".join(query_parts) if query_parts else "market conditions"
        
        return await self.search_memories(
            query=query,
            agent_type=agent_type,
            limit=limit,
            min_importance=0.5
        )
    
    async def update_outcome(
        self,
        memory_id: str,
        outcome: str,
        success: bool
    ) -> bool:
        """Update the outcome of a stored memory."""
        if not self.collection:
            return False
        
        try:
            # Adjust importance based on outcome
            importance_delta = 0.1 if success else -0.05
            
            obj = self.collection.query.fetch_object_by_id(memory_id)
            if obj:
                new_importance = min(1.0, max(0.0, obj.properties["importance"] + importance_delta))
                
                self.collection.data.update(
                    uuid=memory_id,
                    properties={
                        "outcome": outcome,
                        "importance": new_importance
                    }
                )
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to update outcome: {e}")
            return False
    
    async def consolidate_memories(
        self,
        agent_id: str,
        max_memories: int = 1000
    ) -> int:
        """Consolidate old memories to save space."""
        if not self.collection:
            return 0
        
        try:
            # Get all memories for agent
            memories = await self.get_agent_memories(agent_id, limit=max_memories + 100)
            
            if len(memories) <= max_memories:
                return 0
            
            # Sort by importance and recency
            memories.sort(key=lambda m: (m.importance, m.timestamp.timestamp()), reverse=True)
            
            # Keep top memories, delete rest
            to_delete = memories[max_memories:]
            deleted = 0
            
            for memory in to_delete:
                try:
                    self.collection.data.delete_by_id(memory.id)
                    deleted += 1
                except:
                    pass
            
            logger.info(f"Consolidated {deleted} memories for agent {agent_id}")
            return deleted
            
        except Exception as e:
            logger.error(f"Memory consolidation failed: {e}")
            return 0
    
    async def get_learned_patterns(
        self,
        agent_id: str,
        min_occurrences: int = 3
    ) -> List[Dict[str, Any]]:
        """Extract learned patterns from agent memories."""
        memories = await self.get_agent_memories(agent_id, limit=500)
        
        # Group by decision type and outcome
        patterns = {}
        for memory in memories:
            key = f"{memory.decision_type}:{memory.outcome}"
            if key not in patterns:
                patterns[key] = {
                    "decision_type": memory.decision_type,
                    "outcome": memory.outcome,
                    "count": 0,
                    "avg_importance": 0,
                    "contexts": []
                }
            
            patterns[key]["count"] += 1
            patterns[key]["avg_importance"] += memory.importance
            patterns[key]["contexts"].append(memory.context)
        
        # Calculate averages and filter
        result = []
        for pattern in patterns.values():
            if pattern["count"] >= min_occurrences:
                pattern["avg_importance"] /= pattern["count"]
                # Only keep first few contexts
                pattern["contexts"] = pattern["contexts"][:3]
                result.append(pattern)
        
        return sorted(result, key=lambda p: p["count"], reverse=True)
    
    def close(self):
        """Close the Weaviate connection."""
        if self.client:
            self.client.close()
            logger.info("Closed Weaviate connection")


# Global instance
_memory_store: Optional[AgentMemoryStore] = None


def get_memory_store(
    weaviate_url: str = "http://localhost:8080"
) -> AgentMemoryStore:
    """Get or create the global memory store instance."""
    global _memory_store
    
    if _memory_store is None:
        _memory_store = AgentMemoryStore(weaviate_url)
    
    return _memory_store
