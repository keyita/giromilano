"""Tests for GiroMilano ATM API client."""
import asyncio
import pytest
from unittest.mock import MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.giromilano.client import GiromilanoClient

class TestGiromilanoClient:
    """Test class for GiroMilanoClient."""
    
    @pytest.mark.asyncio
    async def test_search_stops(self):
        """Test searching for stops with the actual API."""
        # Create mock hass
        hass = MagicMock(spec=HomeAssistant)
        
        # Mock client session and response
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = [
            {
                "Code": "4237006",
                "Description": "Cadorna FN Triennale M1",
                "Location": {"X": 9.17593475729466, "Y": 45.468013861987323},
                "CustomerCode": "-51",
                "Municipality": "Milano",
                "Address": "P.le Cadorna",
                "Lines": [
                    {
                        "Line": {
                            "LineId": "-1",
                            "LineCode": "-1",
                            "LineDescription": "Sesto FS - Rho Fieramilano/Bisceglie"
                        }
                    }
                ]
            }
        ]
        
        mock_session = MagicMock()
        mock_session.get.return_value.__aenter__.return_value = mock_resp
        
        # Create client with mocked session
        client = GiromilanoClient(hass, "test_cookie")
        client._session = mock_session
        
        # Call the method
        results = await client.search_stops("duomo")
        
        # Verify results
        assert isinstance(results, list)
        assert len(results) > 0
        assert "customerCode" in results[0]
        assert "description" in results[0]
        assert "address" in results[0]
        assert "lines" in results[0]
        
        # Verify expected call
        mock_session.get.assert_called_once()
        url = mock_session.get.call_args[0][0]
        assert "stops/search/duomo" in url
    
    @pytest.mark.asyncio
    async def test_get_stop_data(self):
        """Test getting stop data with the actual API."""
        # Create mock hass
        hass = MagicMock(spec=HomeAssistant)
        
        # Mock client session and response
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "Code": "5328890",
            "Description": "P.za Firenze",
            "Location": {"X": 9.1563422307110454, "Y": 45.488520021312418},
            "CustomerCode": "10989",
            "Municipality": "Milano",
            "Address": "P.za Firenze",
            "Lines": [
                {
                    "Line": {
                        "LineId": "19",
                        "LineCode": "19",
                        "LineDescription": "P.za Castelli - Lambrate FS M2"
                    },
                    "Direction": "1",
                    "WaitMessage": "8 min",
                    "TrafficBulletins": [
                        {
                            "Title": "Test Bulletin",
                            "Body": "Test Body",
                            "PublicationDate": "2025-09-09T05:48:25Z",
                            "ExpirationaDate": "2025-09-14T21:55:00Z"
                        }
                    ]
                }
            ]
        }
        
        mock_session = MagicMock()
        mock_session.get.return_value.__aenter__.return_value = mock_resp
        
        # Create client with mocked session
        client = GiromilanoClient(hass, "test_cookie")
        client._session = mock_session
        
        # Call the method
        result = await client.get_stop_data("10989")
        
        # Verify results
        assert isinstance(result, dict)
        assert "stop_info" in result
        assert "lines" in result
        assert len(result["lines"]) > 0
        assert "traffic_bulletins" in result
        
        # Check line details
        line = result["lines"][0]
        assert line["line_code"] == "19"
        assert line["wait_message"] == "8 min"
        assert "traffic_bulletins" in line
        
        # Verify expected call
        mock_session.get.assert_called_once()
        url = mock_session.get.call_args[0][0]
        assert "stops/10989" in url
