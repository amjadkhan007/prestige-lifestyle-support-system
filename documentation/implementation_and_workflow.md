# Prestige Lifestyle Support System

## Implementation and Workflow Documentation

### 1. Project Overview

The Prestige Lifestyle Support System is a Python-based customer complaint analysis application that combines automated data processing with AI-assisted analysis and human verification.

The system processes customer complaints, generates structured AI prompts, validates AI responses, supports human review, and produces draft, final and management reports.

### 2. Technology Used

- Python 3
- CSV and JSON for data storage and exchange
- Python logging for application activity
- AI-assisted complaint analysis using structured prompts
- Pytest for automated testing
- Git and GitHub for version control
- Visual Studio Code as the development environment

### 3. System Workflow

1. **Data loading and validation:** Load customer complaints from CSV and validate required fields and duplicate customer IDs.
2. **Prompt generation:** Generate an individual AI prompt for each complaint using a reusable prompt template.
3. **AI analysis:** Analyse complaints and produce structured JSON responses containing category, priority, summary, recommended resolution and suggested customer response.
4. **AI response validation:** Check response structure, required fields, data types, categories, priorities and complaint IDs.
5. **Human review:** Review AI recommendations and approve, modify, reject or leave them pending.
6. **Report generation:** Generate draft reports containing all valid AI analyses and final reports containing only approved or modified recommendations.
7. **Management reporting:** Generate a management report showing complaint statistics, AI classifications, critical cases, recurring concerns, recommendations and review status.

### 4. AI Integration and Responsible Use

AI is used to interpret complaint text and suggest classifications and resolutions. Structured prompts instruct the AI to use only supplied information and avoid inventing company policies or making unsupported commitments.

AI-generated recommendations are not automatically treated as approved customer responses. Human review is required before recommendations are included in the final customer-facing report.

### 5. Validation and Testing

The application validates input records, AI response structures, complaint IDs and human review records. Automated tests are maintained using pytest.

The management report compares original and AI classification distributions. Recurring concerns are identified using Python keyword rules. These keyword-based counts are indicators and may overlap.

### 6. Current Limitations

- Python currently compares classification distributions rather than independently classifying every complaint for record-by-record comparison with AI.
- AI confidence values are model-provided estimates, not independently measured accuracy.
- Keyword-based recurring issue detection does not establish verified root causes.
- Pending human reviews are excluded from final customer-facing reports.

### 7. Conclusion

The project demonstrates a practical workflow combining Python data processing, AI-assisted analysis, structured validation, human oversight and automated reporting. The design separates AI suggestions from verified decisions to support more reliable customer service operations.
