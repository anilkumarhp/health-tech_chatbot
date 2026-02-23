import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.llm_service import llm_service
from app.services.external_service import external_service
from app.services import conversation_service
from app.services.medical_knowledge import medical_knowledge
from app.db.models.conversation import Message
from app.core.exceptions import InvalidInputException, LLMServiceException
from app.core.error_handler import error_handler
from app.core.tracing import get_tracer
import re

logger = logging.getLogger(__name__)
tracer = get_tracer()

class ChatService:
    async def process_message(self, message: str, conversation_history: List[Dict[str, str]], token: Optional[str] = None, db: Optional[AsyncSession] = None, conversation_id: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Process a chat message and generate a response."""
        with tracer.start_as_current_span("chat.process_message") as span:
            span.set_attribute("message.length", len(message))
            span.set_attribute("has_token", token is not None)
            
            if not message or not message.strip():
                raise InvalidInputException("Message cannot be empty")
                
            try:
                # Check if user is logged in
                user_data = None
                if token:
                    with tracer.start_as_current_span("chat.check_user_auth"):
                        user_data = await external_service.check_user_logged_in(token)
                        if user_data and not user_id:
                            user_id = user_data.get("id")
                            span.set_attribute("user.id", user_id)
                
                # Save user message to database if db session provided
                if db and user_id:
                    with tracer.start_as_current_span("chat.save_user_message"):
                        conversation = await conversation_service.get_or_create_conversation(db, user_id, conversation_id)
                        user_message = Message(conversation_id=conversation.id, role="user", content=message)
                        db.add(user_message)
                        await db.flush()
                
                # Detect intent from the message
                intent = self._detect_intent(message)
                span.set_attribute("intent", intent)
                
                if intent == "appointment":
                    # Handle appointment scheduling
                    response_data = await self._handle_appointment(message, conversation_history, user_data, token)
                elif intent == "medical_question":
                    # Handle general medical questions with LLM
                    response_data = await self._handle_medical_question(message, conversation_history)
                else:
                    # Default to general LLM response
                    try:
                        response = await llm_service.generate_completion(message)
                        response_data = {"response": response, "intent": "general"}
                    except LLMServiceException:
                        response_data = {"response": "I'm sorry, I'm having trouble processing your request right now. Please try again later.", "intent": "error"}
                
                # Save assistant response to database if db session provided
                if db and user_id and response_data.get("response"):
                    with tracer.start_as_current_span("chat.save_assistant_message"):
                        assistant_message = Message(conversation_id=conversation.id, role="assistant", content=response_data["response"])
                        db.add(assistant_message)
                        await db.commit()
                        response_data["conversation_id"] = str(conversation.id)
                
                return response_data
                    
            except InvalidInputException:
                raise
            except Exception as e:
                span.record_exception(e)
                error_handler.log_error(e, {"message": message, "user_id": user_id})
                return error_handler.get_user_friendly_error("unknown_error")
    
    def _detect_intent(self, message: str) -> str:
        """Detect the intent of the message."""
        if not message:
            return "general"
            
        message = message.lower().strip()
        
        # Appointment related keywords
        appointment_keywords = ["appointment", "schedule", "book", "visit", "see a doctor", "consult", "consultation"]
        
        for keyword in appointment_keywords:
            if keyword in message:
                return "appointment"
        
        # Medical question keywords
        medical_keywords = ["symptom", "treatment", "medicine", "disease", "condition", "pain", "diagnosis", "prescription"]
        
        for keyword in medical_keywords:
            if keyword in message:
                return "medical_question"
        
        return "general"
    
    async def _handle_appointment(self, message: str, conversation_history: List[Dict[str, str]], user_data: Optional[Dict[str, Any]], token: Optional[str]) -> Dict[str, Any]:
        """Handle appointment scheduling."""
        # Extract entities from the message
        hospital_name = self._extract_entity(message, "hospital")
        doctor_name = self._extract_entity(message, "doctor")
        date = self._extract_entity(message, "date")
        
        # If user is not logged in, ask them to log in
        if not user_data:
            return {
                "response": "To schedule an appointment, you need to be logged in. Please log in to your account first.",
                "intent": "appointment",
                "requires_auth": True
            }
        
        # If hospital is not specified, get hospitals and ask user to choose
        if not hospital_name:
            hospitals = await external_service.get_hospitals()
            if not hospitals:
                return {
                    "response": "I couldn't find any hospitals in our system. Please try again later.",
                    "intent": "appointment"
                }
            
            hospital_list = ", ".join([h.get("name", "Unknown") for h in hospitals[:5] if h.get("name")])
            return {
                "response": f"Which hospital would you like to schedule an appointment at? We have: {hospital_list}",
                "intent": "appointment",
                "hospitals": hospitals[:5]
            }
        
        # If hospital is specified but doctor is not, get doctors for that hospital
        if hospital_name and not doctor_name:
            hospitals = await external_service.get_hospitals(hospital_name)
            if not hospitals:
                return {
                    "response": f"I couldn't find a hospital named '{hospital_name}'. Could you please specify a different hospital?",
                    "intent": "appointment"
                }
            
            hospital_id = hospitals[0].get("id")
            if not hospital_id:
                return {
                    "response": "I'm having trouble accessing hospital information. Please try again later.",
                    "intent": "appointment"
                }
                
            doctors = await external_service.get_doctors(hospital_id=hospital_id)
            
            if not doctors:
                return {
                    "response": f"I couldn't find any doctors at {hospitals[0].get('name', 'the hospital')}. Please try a different hospital.",
                    "intent": "appointment"
                }
            
            doctor_list = ", ".join([f"Dr. {d.get('name', 'Unknown')} ({d.get('specialty', 'General')})" for d in doctors[:5] if d.get('name')])
            return {
                "response": f"Which doctor would you like to see at {hospitals[0].get('name', 'the hospital')}? We have: {doctor_list}",
                "intent": "appointment",
                "doctors": doctors[:5]
            }
        
        # If both hospital and doctor are specified but date is not, ask for date
        if hospital_name and doctor_name and not date:
            hospitals = await external_service.get_hospitals(hospital_name)
            if not hospitals:
                return {
                    "response": f"I couldn't find a hospital named '{hospital_name}'. Could you please specify a different hospital?",
                    "intent": "appointment"
                }
            
            hospital_id = hospitals[0].get("id")
            if not hospital_id:
                return {
                    "response": "I'm having trouble accessing hospital information. Please try again later.",
                    "intent": "appointment"
                }
                
            doctors = await external_service.get_doctors(hospital_id=hospital_id)
            
            matching_doctors = [d for d in doctors if d.get("name") and doctor_name.lower() in d["name"].lower()]
            if not matching_doctors:
                return {
                    "response": f"I couldn't find Dr. {doctor_name} at {hospitals[0].get('name', 'the hospital')}. Please specify a different doctor.",
                    "intent": "appointment"
                }
            
            return {
                "response": f"When would you like to schedule your appointment with Dr. {matching_doctors[0].get('name', 'the doctor')} at {hospitals[0].get('name', 'the hospital')}? Please specify a date.",
                "intent": "appointment",
                "doctor": matching_doctors[0]
            }
        
        # If all information is provided, check available slots
        if hospital_name and doctor_name and date:
            hospitals = await external_service.get_hospitals(hospital_name)
            if not hospitals:
                return {
                    "response": f"I couldn't find a hospital named '{hospital_name}'. Could you please specify a different hospital?",
                    "intent": "appointment"
                }
            
            hospital_id = hospitals[0].get("id")
            if not hospital_id:
                return {
                    "response": "I'm having trouble accessing hospital information. Please try again later.",
                    "intent": "appointment"
                }
                
            doctors = await external_service.get_doctors(hospital_id=hospital_id)
            
            matching_doctors = [d for d in doctors if d.get("name") and doctor_name.lower() in d["name"].lower()]
            if not matching_doctors:
                return {
                    "response": f"I couldn't find Dr. {doctor_name} at {hospitals[0].get('name', 'the hospital')}. Please specify a different doctor.",
                    "intent": "appointment"
                }
            
            doctor_id = matching_doctors[0].get("id")
            if not doctor_id:
                return {
                    "response": "I'm having trouble accessing doctor information. Please try again later.",
                    "intent": "appointment"
                }
                
            slots = await external_service.get_available_slots(doctor_id=doctor_id, date=date)
            
            if not slots:
                return {
                    "response": f"I couldn't find any available slots for Dr. {matching_doctors[0].get('name', 'the doctor')} on {date}. Would you like to try a different date?",
                    "intent": "appointment"
                }
            
            slot_list = ", ".join([s.get("time", "Unknown time") for s in slots[:5] if s.get("time")])
            return {
                "response": f"The following slots are available for Dr. {matching_doctors[0].get('name', 'the doctor')} on {date}: {slot_list}. Which time would you prefer? Please reply with the slot time to confirm your booking.",
                "intent": "appointment",
                "slots": slots[:5],
                "booking_context": {
                    "hospital_id": hospital_id,
                    "doctor_id": doctor_id,
                    "doctor_name": matching_doctors[0].get('name'),
                    "hospital_name": hospitals[0].get('name'),
                    "date": date,
                    "step": "slot_selection"
                }
            }
        
        # Default response if we can't determine the next step
        return {
            "response": "I need more information to schedule your appointment. Could you please provide details about which hospital and doctor you'd like to see?",
            "intent": "appointment"
        }
    
    async def _handle_slot_confirmation(self, message: str, booking_context: Dict[str, Any], user_data: Dict[str, Any], token: str) -> Dict[str, Any]:
        """Handle slot confirmation and booking."""
        selected_time = self._extract_time_from_message(message)
        
        if not selected_time:
            return {
                "response": "I couldn't understand the time you selected. Please specify the exact time slot you want to book.",
                "intent": "appointment"
            }
        
        # Book the appointment
        booking_result = await external_service.book_appointment(
            user_id=user_data.get("id"),
            doctor_id=booking_context["doctor_id"],
            slot_time=selected_time,
            date=booking_context["date"],
            token=token
        )
        
        if booking_result:
            return {
                "response": f"✅ Appointment confirmed! Your appointment with Dr. {booking_context['doctor_name']} at {booking_context['hospital_name']} is scheduled for {booking_context['date']} at {selected_time}. Appointment ID: {booking_result.get('id', 'N/A')}",
                "intent": "appointment",
                "appointment_confirmed": True,
                "appointment_details": booking_result
            }
        else:
            return {
                "response": "Sorry, I couldn't book your appointment. The slot might no longer be available. Please try selecting a different time slot.",
                "intent": "appointment"
            }
    
    def _extract_time_from_message(self, message: str) -> Optional[str]:
        """Extract time from user message."""
        import re
        message = message.lower().strip()
        
        # Look for time patterns
        time_patterns = [
            r"(\d{1,2}:\d{2}\s*(?:am|pm))",  # "2:30 PM"
            r"(\d{1,2}\s*(?:am|pm))",        # "2 PM"
            r"(\d{1,2}:\d{2})",              # "14:30"
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, message)
            if match:
                return match.group(1).strip()
        
        return None
    
    async def _handle_medical_question(self, message: str, conversation_history: List[Dict[str, str]]) -> Dict[str, Any]:
        """Handle general medical questions using medical knowledge and LLM."""
        with tracer.start_as_current_span("chat.handle_medical_question"):
            # Check for emergency symptoms first
            if medical_knowledge.is_emergency_symptom(message):
                return {
                    "response": medical_knowledge.get_emergency_response(),
                    "intent": "emergency",
                    "priority": "high"
                }
            
            # Check for specific symptom information
            symptom_info = self._extract_symptom_info(message)
            if symptom_info:
                return {
                    "response": symptom_info,
                    "intent": "medical_question",
                    "type": "symptom_info"
                }
            
            # Check for medication information
            medication_info = self._extract_medication_info(message)
            if medication_info:
                return {
                    "response": medication_info,
                    "intent": "medical_question",
                    "type": "medication_info"
                }
            
            # Fall back to LLM for general medical questions
            system_prompt = """
            You are a healthcare assistant for an eHealth platform. Provide helpful, accurate information about general health topics.
            
            Important guidelines:
            1. DO NOT provide specific medical advice or diagnosis.
            2. Always recommend consulting with a healthcare professional for specific medical concerns.
            3. Provide general information about common health conditions, treatments, and preventive measures.
            4. Be empathetic and supportive in your responses.
            5. If you're unsure about something, acknowledge your limitations.
            """
            
            try:
                response = await llm_service.generate_completion(message, system_prompt)
                return {"response": response, "intent": "medical_question"}
            except LLMServiceException:
                return {
                    "response": "I'm sorry, I'm having trouble processing your medical question right now. Please consult with a healthcare professional for medical advice.",
                    "intent": "medical_question"
                }
    
    def _extract_symptom_info(self, message: str) -> Optional[str]:
        """Extract and return symptom information if found."""
        # Common symptom keywords
        symptom_keywords = ["fever", "headache", "cough", "stomach pain", "pain", "ache"]
        
        message_lower = message.lower()
        for keyword in symptom_keywords:
            if keyword in message_lower:
                symptom_info = medical_knowledge.get_symptom_info(keyword)
                if symptom_info:
                    return medical_knowledge.format_symptom_response(symptom_info, keyword)
        
        return None
    
    def _extract_medication_info(self, message: str) -> Optional[str]:
        """Extract and return medication information if found."""
        # Common medication keywords
        med_keywords = ["paracetamol", "ibuprofen", "aspirin", "medicine", "medication", "drug"]
        
        message_lower = message.lower()
        for keyword in med_keywords:
            if keyword in message_lower:
                med_info = medical_knowledge.get_medication_info(keyword)
                if med_info:
                    return medical_knowledge.format_medication_response(med_info, keyword)
        
        return None
    
    def _extract_entity(self, message: str, entity_type: str) -> Optional[str]:
        """Extract entities from the message."""
        if not message:
            return None
            
        message = message.lower().strip()
        
        if entity_type == "hospital":
            # Look for hospital names
            hospital_pattern = r"(?:at|in|to) (?:the )?([a-z ]+) hospital"
            match = re.search(hospital_pattern, message)
            if match:
                return match.group(1).strip()
            
            # Look for "hospital" followed by a name
            hospital_pattern = r"hospital (?:called|named) ([a-z ]+?)(?:\.|\?|$| for| to| on)"
            match = re.search(hospital_pattern, message)
            if match:
                return match.group(1).strip()
        
        elif entity_type == "doctor":
            # Look for doctor names
            doctor_pattern = r"(?:with|see) (?:dr\.?|doctor) ([a-z ]+?)(?:\.|\?|$| at| on| for)"
            match = re.search(doctor_pattern, message)
            if match:
                return match.group(1).strip()
        
        elif entity_type == "date":
            # Look for dates
            date_patterns = [
                r"(?:on|for) ([a-z]+ \d{1,2}(?:st|nd|rd|th)?)",  # "on January 15th"
                r"(?:on|for) (\d{1,2}(?:st|nd|rd|th)? (?:of )?[a-z]+)",  # "on 15th of January"
                r"(?:on|for) (\d{1,2}/\d{1,2}(?:/\d{2,4})?)",  # "on 01/15" or "on 01/15/2023"
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, message)
                if match:
                    return match.group(1).strip()
        
        return None

# Singleton instance
chat_service = ChatService()