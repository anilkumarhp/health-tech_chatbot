from typing import Dict, List, Optional, Any
import logging
import json

logger = logging.getLogger(__name__)

class MedicalKnowledgeService:
    def __init__(self):
        self.common_symptoms = {
            "fever": {
                "description": "Elevated body temperature, usually above 100.4°F (38°C)",
                "common_causes": ["Viral infections", "Bacterial infections", "Heat exhaustion", "Medications"],
                "when_to_see_doctor": "If fever is above 103°F (39.4°C) or persists for more than 3 days",
                "home_care": ["Rest", "Stay hydrated", "Use fever reducers as directed"]
            },
            "headache": {
                "description": "Pain in the head or upper neck",
                "common_causes": ["Tension", "Dehydration", "Stress", "Sinus problems"],
                "when_to_see_doctor": "If sudden, severe, or accompanied by vision changes",
                "home_care": ["Rest in quiet, dark room", "Stay hydrated", "Apply cold/warm compress"]
            },
            "cough": {
                "description": "Reflex action to clear airways",
                "common_causes": ["Common cold", "Allergies", "Acid reflux", "Smoking"],
                "when_to_see_doctor": "If persistent for more than 3 weeks or with blood",
                "home_care": ["Stay hydrated", "Use humidifier", "Honey for sore throat"]
            },
            "stomach pain": {
                "description": "Discomfort in the abdominal area",
                "common_causes": ["Indigestion", "Gas", "Food poisoning", "Stress"],
                "when_to_see_doctor": "If severe, persistent, or with fever/vomiting",
                "home_care": ["Rest", "Stay hydrated", "Avoid solid foods temporarily"]
            }
        }
        
        self.common_medications = {
            "paracetamol": {
                "generic_name": "Acetaminophen",
                "uses": ["Pain relief", "Fever reduction"],
                "dosage": "Adults: 500-1000mg every 4-6 hours, max 4000mg/day",
                "precautions": ["Don't exceed maximum dose", "Avoid with liver problems"],
                "side_effects": ["Rare when used as directed", "Liver damage with overdose"]
            },
            "ibuprofen": {
                "generic_name": "Ibuprofen",
                "uses": ["Pain relief", "Fever reduction", "Anti-inflammatory"],
                "dosage": "Adults: 200-400mg every 4-6 hours, max 1200mg/day",
                "precautions": ["Take with food", "Avoid with kidney problems"],
                "side_effects": ["Stomach upset", "Increased bleeding risk"]
            },
            "aspirin": {
                "generic_name": "Acetylsalicylic acid",
                "uses": ["Pain relief", "Fever reduction", "Blood thinner"],
                "dosage": "Adults: 325-650mg every 4 hours for pain",
                "precautions": ["Not for children under 16", "Avoid with bleeding disorders"],
                "side_effects": ["Stomach irritation", "Increased bleeding"]
            }
        }
        
        self.emergency_symptoms = [
            "chest pain", "difficulty breathing", "severe bleeding", "unconsciousness",
            "severe burns", "poisoning", "severe allergic reaction", "stroke symptoms",
            "heart attack", "severe head injury"
        ]
    
    def get_symptom_info(self, symptom: str) -> Optional[Dict[str, Any]]:
        """Get information about a symptom."""
        symptom_lower = symptom.lower().strip()
        
        # Direct match
        if symptom_lower in self.common_symptoms:
            return self.common_symptoms[symptom_lower]
        
        # Partial match
        for key, info in self.common_symptoms.items():
            if symptom_lower in key or key in symptom_lower:
                return info
        
        return None
    
    def get_medication_info(self, medication: str) -> Optional[Dict[str, Any]]:
        """Get information about a medication."""
        med_lower = medication.lower().strip()
        
        # Direct match
        if med_lower in self.common_medications:
            return self.common_medications[med_lower]
        
        # Partial match
        for key, info in self.common_medications.items():
            if med_lower in key or key in med_lower:
                return info
        
        return None
    
    def is_emergency_symptom(self, text: str) -> bool:
        """Check if text contains emergency symptoms."""
        text_lower = text.lower()
        return any(symptom in text_lower for symptom in self.emergency_symptoms)
    
    def get_emergency_response(self) -> str:
        """Get emergency response message."""
        return """🚨 MEDICAL EMERGENCY DETECTED 🚨

This appears to be a medical emergency. Please:

1. Call emergency services immediately:
   - Ambulance: 102 or 108
   - Police: 100
   - Fire: 101

2. If possible, go to the nearest emergency room

3. Stay calm and follow emergency operator instructions

I am an AI assistant and cannot provide emergency medical care. Please seek immediate professional medical help."""
    
    def format_symptom_response(self, symptom_info: Dict[str, Any], symptom: str) -> str:
        """Format symptom information into a helpful response."""
        response = f"**About {symptom.title()}:**\n\n"
        response += f"📋 **Description:** {symptom_info['description']}\n\n"
        response += f"🔍 **Common Causes:**\n"
        for cause in symptom_info['common_causes']:
            response += f"• {cause}\n"
        response += f"\n⚠️ **When to See a Doctor:** {symptom_info['when_to_see_doctor']}\n\n"
        response += f"🏠 **Home Care:**\n"
        for care in symptom_info['home_care']:
            response += f"• {care}\n"
        response += f"\n⚕️ **Important:** This is general information only. Please consult a healthcare professional for proper diagnosis and treatment."
        
        return response
    
    def format_medication_response(self, med_info: Dict[str, Any], medication: str) -> str:
        """Format medication information into a helpful response."""
        response = f"**About {medication.title()}:**\n\n"
        response += f"💊 **Generic Name:** {med_info['generic_name']}\n\n"
        response += f"🎯 **Uses:**\n"
        for use in med_info['uses']:
            response += f"• {use}\n"
        response += f"\n📏 **Typical Dosage:** {med_info['dosage']}\n\n"
        response += f"⚠️ **Precautions:**\n"
        for precaution in med_info['precautions']:
            response += f"• {precaution}\n"
        response += f"\n🔍 **Possible Side Effects:**\n"
        for side_effect in med_info['side_effects']:
            response += f"• {side_effect}\n"
        response += f"\n⚕️ **Important:** Always consult a doctor or pharmacist before taking any medication. Follow prescribed dosages only."
        
        return response

# Global instance
medical_knowledge = MedicalKnowledgeService()