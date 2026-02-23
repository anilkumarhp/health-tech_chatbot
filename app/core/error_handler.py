from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ErrorHandler:
    """Handle errors and provide user-friendly messages."""
    
    @staticmethod
    def get_user_friendly_error(error_type: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get user-friendly error message based on error type."""
        
        error_messages = {
            "service_unavailable": {
                "message": "I'm having trouble connecting to our services right now. Please try again in a few moments.",
                "suggestion": "You can also try refreshing the page or checking your internet connection."
            },
            "authentication_required": {
                "message": "You need to be logged in to use this feature.",
                "suggestion": "Please log in to your account and try again."
            },
            "rate_limit_exceeded": {
                "message": "You're sending messages too quickly. Please slow down a bit.",
                "suggestion": "Wait a moment before sending your next message."
            },
            "invalid_input": {
                "message": "I didn't understand your request. Could you please rephrase it?",
                "suggestion": "Try being more specific about what you need help with."
            },
            "appointment_booking_failed": {
                "message": "I couldn't book your appointment right now.",
                "suggestion": "The time slot might no longer be available. Please try selecting a different time or contact the hospital directly."
            },
            "hospital_service_error": {
                "message": "I'm having trouble accessing hospital information.",
                "suggestion": "Please try again later or contact the hospital directly for assistance."
            },
            "llm_service_error": {
                "message": "I'm having trouble processing your question right now.",
                "suggestion": "Please try rephrasing your question or ask something else."
            },
            "database_error": {
                "message": "I'm experiencing some technical difficulties.",
                "suggestion": "Please try again in a few moments. Your conversation history is safe."
            },
            "timeout_error": {
                "message": "The request is taking longer than expected.",
                "suggestion": "Please try again. If the problem persists, the service might be busy."
            },
            "unknown_error": {
                "message": "Something unexpected happened.",
                "suggestion": "Please try again or contact support if the problem continues."
            }
        }
        
        error_info = error_messages.get(error_type, error_messages["unknown_error"])
        
        response = {
            "response": f"😔 {error_info['message']}",
            "intent": "error",
            "error_type": error_type,
            "suggestion": error_info['suggestion']
        }
        
        # Add context-specific information
        if context:
            if error_type == "rate_limit_exceeded" and "retry_after" in context:
                response["response"] += f" Please wait {context['retry_after']} seconds."
            elif error_type == "appointment_booking_failed" and "appointment_details" in context:
                response["response"] += f" (Reference: {context['appointment_details']})"
        
        return response
    
    @staticmethod
    def handle_external_service_error(service_name: str, status_code: int) -> Dict[str, Any]:
        """Handle external service errors with specific messages."""
        
        if status_code == 404:
            return ErrorHandler.get_user_friendly_error("service_unavailable", {
                "service": service_name,
                "details": "The requested information was not found."
            })
        elif status_code == 401 or status_code == 403:
            return ErrorHandler.get_user_friendly_error("authentication_required")
        elif status_code == 429:
            return ErrorHandler.get_user_friendly_error("rate_limit_exceeded")
        elif status_code >= 500:
            return ErrorHandler.get_user_friendly_error("service_unavailable", {
                "service": service_name
            })
        else:
            return ErrorHandler.get_user_friendly_error("unknown_error", {
                "service": service_name,
                "status_code": status_code
            })
    
    @staticmethod
    def get_fallback_response() -> Dict[str, Any]:
        """Get a fallback response when all else fails."""
        return {
            "response": "I'm here to help! You can ask me about:\n\n• Booking appointments with doctors\n• General health information\n• Finding hospitals and healthcare services\n• Medical questions (general information only)\n\nWhat would you like to know?",
            "intent": "general",
            "suggestions": [
                "Book an appointment",
                "Find a doctor",
                "Health information",
                "Emergency contacts"
            ]
        }
    
    @staticmethod
    def log_error(error: Exception, context: Dict[str, Any] = None):
        """Log error with context for debugging."""
        error_details = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context or {}
        }
        logger.error(f"Chat service error: {error_details}")

# Global error handler instance
error_handler = ErrorHandler()