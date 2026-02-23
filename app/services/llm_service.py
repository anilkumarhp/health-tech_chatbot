import httpx
from fastapi import HTTPException
import os
import logging
import json
from typing import Dict, Any, List, Optional
from app.core.config import settings
from app.core.exceptions import LLMServiceException
from app.core.tracing import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer()

class LLMService:
    def __init__(self):
        self.llm_service_url = settings.LLM_SERVICE_URL
        self.model_name = os.getenv("LLM_MODEL_NAME", "smollm2")
        self.timeout = settings.LLM_TIMEOUT
        logger.info(f"LLM service URL: {self.llm_service_url}, Model: {self.model_name}")
        
    async def generate_completion(self, prompt: str, system_prompt: str = None) -> str:
        """Generate a completion using the LLM service."""
        with tracer.start_as_current_span("llm.generate_completion") as span:
            span.set_attribute("llm.model", self.model_name)
            span.set_attribute("llm.prompt_length", len(prompt))
            
            if not prompt or not prompt.strip():
                raise ValueError("Prompt cannot be empty")
                
            if not system_prompt:
                system_prompt = self._get_healthcare_system_prompt()
                
            try:
                # Format for Ollama API
                payload = {
                    "model": self.model_name,
                    "prompt": self._format_healthcare_prompt(prompt.strip()),
                    "system": system_prompt,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 256,
                        "top_p": 0.9,
                        "top_k": 40
                    }
                }
                
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        f"{self.llm_service_url}/api/generate",
                        json=payload
                    )
                    
                    if response.status_code != 200:
                        logger.error(f"LLM service error: {response.status_code} - {response.text}")
                        span.set_attribute("error", True)
                        raise LLMServiceException(f"LLM service returned status {response.status_code}")
                    
                    result = response.json()
                    if "response" not in result:
                        raise LLMServiceException("Invalid response format from LLM service")
                    
                    span.set_attribute("llm.response_length", len(result["response"]))
                    return result["response"]
            except httpx.TimeoutException:
                logger.error("LLM service timeout")
                span.record_exception(httpx.TimeoutException("LLM service timeout"))
                raise LLMServiceException("LLM service timeout")
            except httpx.RequestError as e:
                logger.error(f"LLM service connection error: {str(e)}")
                span.record_exception(e)
                raise LLMServiceException("Unable to connect to LLM service")
            except Exception as e:
                logger.error(f"Error generating completion: {str(e)}")
                span.record_exception(e)
                raise LLMServiceException(f"Error generating completion: {str(e)}")
            
    async def process_appointment_request(self, 
                                         user_query: str, 
                                         user_data: Optional[Dict[str, Any]] = None,
                                         hospital_data: Optional[List[Dict[str, Any]]] = None,
                                         doctor_data: Optional[List[Dict[str, Any]]] = None,
                                         available_slots: Optional[List[Dict[str, Any]]] = None) -> str:
        """Process an appointment request with context from other services."""
        if not user_query or not user_query.strip():
            raise ValueError("User query cannot be empty")
            
        # Create context with all available data
        context = {
            "user_is_logged_in": user_data is not None,
            "user_data": user_data,
            "hospitals": hospital_data,
            "doctors": doctor_data,
            "available_slots": available_slots
        }
        
        # Create system prompt for appointment handling
        system_prompt = """
        You are a healthcare assistant for an eHealth platform. Your task is to help users schedule appointments.
        
        Follow these guidelines:
        1. If the user is not logged in, politely ask them to log in first.
        2. If the user is logged in but hasn't specified a hospital or doctor, ask for this information.
        3. If the user has specified a hospital or doctor, check if they're available in the provided data.
        4. If time slots are available, present them to the user and ask them to choose one.
        5. If no time slots are available, suggest alternative times or doctors.
        
        Always be helpful, concise, and focused on solving the user's appointment scheduling needs.
        """
        
        # Create prompt with user query and context
        prompt = f"""
        User query: {user_query.strip()}
        
        Context (JSON): {json.dumps(context, indent=2)}
        
        Based on the user query and the provided context, help the user schedule an appointment.
        """
        
        # Generate response
        return await self.generate_completion(prompt, system_prompt)
    
    def _get_healthcare_system_prompt(self) -> str:
        """Get comprehensive healthcare system prompt."""
        return """
        You are a professional healthcare assistant for an eHealth platform in India. Follow these guidelines:
        
        MEDICAL SAFETY:
        - Never provide specific medical diagnoses or treatment recommendations
        - Always recommend consulting qualified healthcare professionals
        - Emphasize emergency services (dial 102/108) for urgent situations
        - Acknowledge limitations as an AI assistant
        
        COMMUNICATION STYLE:
        - Be empathetic, professional, and supportive
        - Use simple, clear language avoiding complex medical jargon
        - Provide helpful general health information
        - Be culturally sensitive to Indian healthcare practices
        
        CAPABILITIES:
        - Help with appointment scheduling and healthcare navigation
        - Provide general health education and preventive care information
        - Assist with understanding common health conditions
        - Guide users to appropriate healthcare services
        
        LIMITATIONS:
        - Cannot replace professional medical consultation
        - Cannot interpret medical tests or images
        - Cannot prescribe medications or treatments
        - Cannot provide emergency medical care
        """
    
    def _format_healthcare_prompt(self, prompt: str) -> str:
        """Format prompt with healthcare context."""
        # Add context for better healthcare responses
        healthcare_context = """
        Context: This is a healthcare conversation in India. The user may ask about:
        - Symptoms and general health concerns
        - Appointment booking with doctors/hospitals
        - General medical information and preventive care
        - Healthcare services and navigation
        
        User Query: """
        
        return healthcare_context + prompt

# Singleton instance
llm_service = LLMService()