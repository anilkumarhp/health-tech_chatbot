import pytest
from app.services.medical_knowledge import medical_knowledge

class TestMedicalKnowledgeService:
    
    def test_get_symptom_info_direct_match(self):
        """Test getting symptom info with direct match."""
        info = medical_knowledge.get_symptom_info("fever")
        assert info is not None
        assert "description" in info
        assert "common_causes" in info
        assert "when_to_see_doctor" in info
        assert "home_care" in info
    
    def test_get_symptom_info_partial_match(self):
        """Test getting symptom info with partial match."""
        info = medical_knowledge.get_symptom_info("head")
        assert info is not None
        assert "head" in info["description"].lower() or "pain" in info["description"].lower()
    
    def test_get_symptom_info_no_match(self):
        """Test getting symptom info with no match."""
        info = medical_knowledge.get_symptom_info("unknown_symptom")
        assert info is None
    
    def test_get_medication_info_direct_match(self):
        """Test getting medication info with direct match."""
        info = medical_knowledge.get_medication_info("paracetamol")
        assert info is not None
        assert "generic_name" in info
        assert "uses" in info
        assert "dosage" in info
        assert "precautions" in info
        assert "side_effects" in info
    
    def test_get_medication_info_no_match(self):
        """Test getting medication info with no match."""
        info = medical_knowledge.get_medication_info("unknown_medication")
        assert info is None
    
    def test_is_emergency_symptom_positive(self):
        """Test emergency symptom detection - positive cases."""
        assert medical_knowledge.is_emergency_symptom("I have chest pain")
        assert medical_knowledge.is_emergency_symptom("difficulty breathing")
        assert medical_knowledge.is_emergency_symptom("severe bleeding")
        assert medical_knowledge.is_emergency_symptom("I think I'm having a heart attack")
    
    def test_is_emergency_symptom_negative(self):
        """Test emergency symptom detection - negative cases."""
        assert not medical_knowledge.is_emergency_symptom("I have a headache")
        assert not medical_knowledge.is_emergency_symptom("mild fever")
        assert not medical_knowledge.is_emergency_symptom("general question")
    
    def test_get_emergency_response(self):
        """Test emergency response message."""
        response = medical_knowledge.get_emergency_response()
        assert "MEDICAL EMERGENCY" in response
        assert "102" in response or "108" in response
        assert "emergency room" in response.lower()
    
    def test_format_symptom_response(self):
        """Test symptom response formatting."""
        symptom_info = medical_knowledge.get_symptom_info("fever")
        response = medical_knowledge.format_symptom_response(symptom_info, "fever")
        
        assert "About Fever:" in response
        assert "Description:" in response
        assert "Common Causes:" in response
        assert "When to See a Doctor:" in response
        assert "Home Care:" in response
        assert "consult a healthcare professional" in response.lower()
    
    def test_format_medication_response(self):
        """Test medication response formatting."""
        med_info = medical_knowledge.get_medication_info("paracetamol")
        response = medical_knowledge.format_medication_response(med_info, "paracetamol")
        
        assert "About Paracetamol:" in response
        assert "Generic Name:" in response
        assert "Uses:" in response
        assert "Typical Dosage:" in response
        assert "Precautions:" in response
        assert "Side Effects:" in response
        assert "consult a doctor" in response.lower()