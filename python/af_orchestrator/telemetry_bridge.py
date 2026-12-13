"""
STAGE 5: Telemetry to Reality Manager Bridge

Ingests parsed MAVLink observations into the Stage 2 Reality Model,
which automatically routes them to the TamperEvidentArchive.
"""

import json
import af_core
from .telemetry_parser import parse_tlog

def ingest_telemetry(tlog_path: str, entity_id: str = "drone_1") -> tuple:
    """
    Parse a .tlog file and ingest all observations into the Reality Model.
    
    Returns:
        tuple: (ingested_count, reality_model_instance)
    """
    reality_model = af_core.PyRealityModel()
    updates = parse_tlog(tlog_path, entity_id)
    
    # StateQuality JSON for valid telemetry
    quality_json = json.dumps({"status": "Valid"})
    
    ingested_count = 0
    for update_dict in updates:
        update_json = json.dumps(update_dict)
        try:
            reality_model.ingest_update_json(update_json, quality_json)
            ingested_count += 1
        except Exception as e:
            print(f"WARNING: Failed to ingest update for {update_dict.get('variable_name')}: {e}")
            
    return ingested_count, reality_model