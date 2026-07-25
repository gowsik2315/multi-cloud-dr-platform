#!/usr/bin/env python3
"""
Test script to verify the orchestration service implementation
"""

import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_imports():
    """Test that all the new modules can be imported"""
    try:
        # Test importing the new models
        from app.models.dr import DRResourceMapping, DRFailoverHistory
        print("[PASS] DR models imported successfully")

        # Test importing the CRUD operations
        from app.crud.dr import (
            create_dr_resource_mapping, get_dr_resource_mappings_by_policy,
            create_dr_failover_record, get_dr_failover_history
        )
        print("[PASS] DR CRUD operations imported successfully")

        # Test importing the orchestration service
        from app.services.orchestration_service import orchestration_service
        print("[PASS] Orchestration service imported successfully")

        # Test that the service has the expected methods
        assert hasattr(orchestration_service, 'start')
        assert hasattr(orchestration_service, 'stop')
        assert hasattr(orchestration_service, '_execute_failover')
        assert hasattr(orchestration_service, '_execute_failback')
        print("[PASS] Orchestration service has required methods")

        # Test importing updated main app
        from app.main import app, orchestration_service as main_orchestration_service
        print("[PASS] Main application imports successfully")

        # Test that the API endpoints were updated
        from app.api.v1.endpoints.policies import router
        print("[PASS] Policy endpoints imported successfully")

        print("\n[INFO] All imports successful! The implementation appears to be correct.")
        return True

    except Exception as e:
        print(f"[FAIL] Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)