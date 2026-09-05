# Backend Hardening for MedTwinAI Research Project

## Overview
This document outlines the hardening measures for auditability, access control, persistent storage, and review logging to support the research project's operational deployment.

## 1. Auditability Implementation

### Logging Framework
```python
import logging
import json
from datetime import datetime

# Centralized logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('audit_log.json'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def log_audit_event(event_type, details, user_id=None):
    """Log audit events for all critical operations"""
    audit_entry = {
        'timestamp': datetime.now().isoformat(),
        'event_type': event_type,
        'user_id': user_id,
        'details': details
    }
    
    logger.info(f"AUDIT: {json.dumps(audit_entry)}")
    return audit_entry
```

### Data Access Logging
- All cohort access operations logged
- Model training session tracking
- Parameter changes and hyperparameter updates
- Result retrieval and export activities

## 2. Access Control Implementation

### Role-Based Access Control (RBAC)
```python
class AccessControl:
    def __init__(self):
        self.roles = {
            'researcher': ['read_cohort', 'train_model', 'view_results'],
            'administrator': ['all_permissions', 'manage_users', 'configure_system'],
            'clinician_reviewer': ['view_results', 'review_export']
        }
    
    def check_permission(self, user_role, required_permission):
        """Verify user has required permissions"""
        return required_permission in self.roles.get(user_role, [])
```

### Secure Data Mounting
- Institutional credential validation before data access
- Encrypted connection to secure storage
- Session-based access tokens
- Time-limited access windows

## 3. Persistent Storage Solutions

### Model Registry Integration
```python
import torch
from pathlib import Path
import json

class ModelRegistry:
    def __init__(self, storage_path):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(exist_ok=True)
    
    def save_model(self, model, metadata):
        """Save model with complete provenance"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_name = f"model_{timestamp}.pt"
        
        # Save model
        torch.save(model.state_dict(), self.storage_path / model_name)
        
        # Save metadata
        metadata_file = self.storage_path / f"{model_name}_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
            
        return model_name
```

## 4. Review Logging and Monitoring

### Clinician Review Flow
```python
def clinician_review_export(results_data, review_comments=None):
    """Export results for clinician review with logging"""
    
    # Generate review export
    export_file = f"clinician_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    review_data = {
        'results': results_data,
        'review_comments': review_comments,
        'export_timestamp': datetime.now().isoformat(),
        'reviewer_id': current_user.id
    }
    
    with open(export_file, 'w') as f:
        json.dump(review_data, f, indent=2)
    
    # Log the export
    log_audit_event(
        event_type='clinician_review_export',
        details={'export_file': export_file, 'reviewer_id': current_user.id}
    )
    
    return export_file
```

## 5. Post-Deployment Governance Plan

### Governance Framework
1. **Data Stewardship**
   - Regular data quality audits
   - Access log reviews (weekly)
   - Compliance checks (monthly)

2. **Model Maintenance**
   - Performance regression testing (quarterly)
   - Retraining schedule based on drift detection
   - Version control for all model iterations

### Evaluation Cadence
- **Daily**: System health monitoring
- **Weekly**: Data quality reports, access log reviews
- **Monthly**: Performance evaluation, compliance check
- **Quarterly**: Full model re-evaluation, stakeholder review
- **Annually**: Comprehensive governance audit

## 6. Operational Deployment Checklist

### Pre-Deployment
- [ ] All access controls configured
- [ ] Audit logging system verified
- [ ] Secure storage paths validated
- [ ] Monitoring systems initialized
- [ ] Clinician review workflows tested

### Post-Deployment
- [ ] Continuous monitoring activated
- [ ] Regular evaluation schedules set
- [ ] Incident response procedures documented
- [ ] Stakeholder training completed
- [ ] Performance baseline established

## 7. Compliance and Security Measures

### Data Protection
- All data encrypted at rest
- Secure transmission protocols (HTTPS/TLS)
- Regular security patches applied
- Access logging for all operations

### Regulatory Compliance
- HIPAA compliance verification
- Institutional review board approval tracking
- Audit trail maintenance for regulatory inspections
- Data retention policies implemented