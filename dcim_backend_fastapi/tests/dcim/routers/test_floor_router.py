import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import get_db
from app.helpers.auth_helper import get_current_user
from app.helpers.rbac_helper import require_at_least_viewer
from app.models.entity_models import Floor

class DummyUser:
    def __init__(self, user_id: int = 1) -> None:
        self.id = user_id
        self.name = "tester"
        self.role = "admin"

class DummyAccessLevel:
    def __init__(self, value: str = "viewer") -> None:
        self.value = value

@pytest.fixture
def mock_db():
    return MagicMock()

@pytest.fixture
def client(mock_db):
    """
    TestClient with dependencies overridden.
    """
    # Disable DB prewarm during app lifespan
    import app.main as main_module
    async def _noop_prewarm(app_logger):
        return None
    main_module._prewarm_database = _noop_prewarm

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = lambda: DummyUser(1)
    app.dependency_overrides[require_at_least_viewer] = lambda: DummyAccessLevel("viewer")

    # Manually include router for test since it's deferred in main app and might not be loaded yet
    from app.dcim.routers.floor_router import router
    app.include_router(router)

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()

def test_get_floor_layout(client, mock_db):
    # Setup mock return data
    mock_floor = MagicMock(spec=Floor)
    mock_floor.id = 1
    mock_floor.name = "Test Floor"
    
    mock_dc = MagicMock()
    mock_dc.id = 10
    mock_dc.name = "Test DC"
    
    mock_rack1 = MagicMock()
    mock_rack1.id = 100
    mock_rack1.name = "R1"
    mock_rack1.status = "active"
    mock_rack1.used_space = 10
    mock_rack1.location_id = 1

    mock_rack2 = MagicMock()
    mock_rack2.id = 101
    mock_rack2.name = "R2"
    mock_rack2.status = "maintenance"
    mock_rack2.used_space = 0
    mock_rack2.location_id = 1

    mock_dc.racks = [mock_rack1, mock_rack2]
    mock_floor.datacenters = [mock_dc]

    # Configure the chained mock call: db.execute(stmt).scalars().first()
    # Note: select(...) returns a statement, not the result. The router passes stmt to execute.
    # We mock execute to return a result object which has scalars() which returns something that has first()
    
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_scalars.first.return_value = mock_floor
    
    mock_db.execute.return_value = mock_result

    # Test API
    response = client.get("/api/dcim/floors/1/floorplan")
    
    assert response.status_code == 200

    data = response.json()
    
    assert data["id"] == 1
    assert data["name"] == "Test Floor"
    assert len(data["datacenters"]) == 1
    assert data["datacenters"][0]["name"] == "Test DC"
    racks = data["datacenters"][0]["racks"]
    assert len(racks) == 2
    assert racks[0]["name"] == "R1"
    assert racks[0]["status"] == "active"

def test_get_floor_layout_not_found(client, mock_db):
    # Configure mock to return None
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_scalars.first.return_value = None
    
    mock_db.execute.return_value = mock_result

    response = client.get("/api/dcim/floors/999/floorplan")
    assert response.status_code == 404
