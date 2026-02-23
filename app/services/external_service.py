import httpx
from fastapi import HTTPException
import os
import logging
from typing import Dict, Any, List, Optional
from app.core.config import settings
from app.core.exceptions import ExternalServiceException

logger = logging.getLogger(__name__)

class ExternalService:
    def __init__(self):
        self.user_service_url = settings.USER_SERVICE_URL
        self.hospital_service_url = os.getenv("HOSPITAL_SERVICE_URL", "http://hospital-management-api:8005")
        self.pharma_service_url = settings.PHARMA_SERVICE_URL
        self.lab_service_url = settings.LAB_SERVICE_URL
        self.timeout = 10.0
        
    async def get_user_data(self, user_id: str, token: str) -> Optional[Dict[str, Any]]:
        """Get user data from the user service."""
        if not user_id or not token:
            return None
            
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.user_service_url}/api/v1/users/{user_id}",
                    headers={"Authorization": f"Bearer {token}"}
                )
                
                if response.status_code == 404:
                    return None
                elif response.status_code != 200:
                    logger.error(f"User service error: {response.status_code} - {response.text}")
                    return None
                
                return response.json()
        except httpx.TimeoutException:
            logger.error("User service timeout")
            return None
        except Exception as e:
            logger.error(f"Error getting user data: {str(e)}")
            return None
            
    async def check_user_logged_in(self, token: str) -> Optional[Dict[str, Any]]:
        """Check if the user is logged in and return their data."""
        if not token or not token.strip():
            return None
            
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.user_service_url}/api/v1/users/me",
                    headers={"Authorization": f"Bearer {token.strip()}"}
                )
                
                if response.status_code == 401:
                    return None
                elif response.status_code != 200:
                    logger.error(f"User service error: {response.status_code} - {response.text}")
                    return None
                
                return response.json()
        except httpx.TimeoutException:
            logger.error("User service timeout")
            return None
        except Exception as e:
            logger.error(f"Error checking user login: {str(e)}")
            return None
            
    async def get_hospitals(self, query: str = None) -> List[Dict[str, Any]]:
        """Get hospitals from the hospital service."""
        try:
            params = {}
            if query and query.strip():
                params["search"] = query.strip()
                
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.hospital_service_url}/api/v1/hospitals",
                    params=params
                )
                
                if response.status_code != 200:
                    logger.error(f"Hospital service error: {response.status_code} - {response.text}")
                    return []
                
                result = response.json()
                return result if isinstance(result, list) else []
        except httpx.TimeoutException:
            logger.error("Hospital service timeout")
            return []
        except Exception as e:
            logger.error(f"Error getting hospitals: {str(e)}")
            return []
            
    async def get_doctors(self, hospital_id: str = None, specialty: str = None) -> List[Dict[str, Any]]:
        """Get doctors from the hospital service."""
        try:
            params = {}
            if hospital_id and hospital_id.strip():
                params["hospital_id"] = hospital_id.strip()
            if specialty and specialty.strip():
                params["specialty"] = specialty.strip()
                
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.hospital_service_url}/api/v1/doctors",
                    params=params
                )
                
                if response.status_code != 200:
                    logger.error(f"Hospital service error: {response.status_code} - {response.text}")
                    return []
                
                result = response.json()
                return result if isinstance(result, list) else []
        except httpx.TimeoutException:
            logger.error("Hospital service timeout")
            return []
        except Exception as e:
            logger.error(f"Error getting doctors: {str(e)}")
            return []
            
    async def get_available_slots(self, doctor_id: str, date: str = None) -> List[Dict[str, Any]]:
        """Get available appointment slots for a doctor."""
        if not doctor_id or not doctor_id.strip():
            return []
            
        try:
            params = {}
            if date and date.strip():
                params["date"] = date.strip()
                
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.hospital_service_url}/api/v1/doctors/{doctor_id.strip()}/slots",
                    params=params
                )
                
                if response.status_code != 200:
                    logger.error(f"Hospital service error: {response.status_code} - {response.text}")
                    return []
                
                result = response.json()
                return result if isinstance(result, list) else []
        except httpx.TimeoutException:
            logger.error("Hospital service timeout")
            return []
        except Exception as e:
            logger.error(f"Error getting available slots: {str(e)}")
            return []
            
    async def book_appointment(self, user_id: str, doctor_id: str, slot_time: str, date: str, token: str) -> Optional[Dict[str, Any]]:
        """Book an appointment."""
        if not all([user_id, doctor_id, slot_time, date, token]):
            return None
            
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.hospital_service_url}/api/v1/appointments",
                    json={
                        "user_id": user_id.strip(),
                        "doctor_id": doctor_id.strip(),
                        "slot_time": slot_time.strip(),
                        "date": date.strip(),
                        "status": "confirmed"
                    },
                    headers={"Authorization": f"Bearer {token.strip()}"}
                )
                
                if response.status_code not in [200, 201]:
                    logger.error(f"Hospital service error: {response.status_code} - {response.text}")
                    return None
                
                return response.json()
        except httpx.TimeoutException:
            logger.error("Hospital service timeout")
            return None
        except Exception as e:
            logger.error(f"Error booking appointment: {str(e)}")
            return None

# Singleton instance
external_service = ExternalService()