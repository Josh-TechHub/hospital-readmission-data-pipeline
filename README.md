# Hospital Readmission Data Pipeline

A data engineering project focused on building a cloud-based data pipeline for hospital readmission analysis using **Snowflake, dbt, and Python**.

The project uses a diabetes hospital encounters dataset to demonstrate raw data ingestion, data transformation, role-based access control, and automated team access management.

## Project Overview

Hospital readmissions can place additional pressure on healthcare systems and increase the cost of patient care. Before meaningful analysis can take place, healthcare data needs to be ingested, organised, and made accessible in a controlled way.

This project focused on building the data infrastructure needed to support that analysis.

## Technology Stack

- **Cloud Data Warehouse:** Snowflake
- **Data Transformation:** dbt Core
- **Programming:** Python
- **API Development:** FastAPI
- **Version Control:** Git and GitHub
- **Data Source:** Diabetes hospital encounters dataset

## Architecture and Workflow

The project was organised around the following workflow:

1. **Data Ingestion:** Loaded the raw hospital encounters dataset into Snowflake.
2. **Data Storage:** Created the Snowflake database, schema, warehouse, and raw data table.
3. **Data Transformation:** Set up a dbt project and developed a staging model to prepare raw data for downstream analysis.
4. **Access Management:** Implemented role-based access control to provide team members with read-only access to the raw dataset.
5. **Access Automation:** Developed Python scripts to support user provisioning and Snowflake access management.
6. **API Development:** Built a FastAPI service to support the portal's password-reset workflow.

## Key Components

### 1. Snowflake Data Infrastructure
- Created the project warehouse, database, and schema.
- Created a raw table for the hospital encounters dataset.
- Configured a CSV file format and internal stage for data loading.
- Loaded and validated the raw dataset.

### 2. dbt Transformation
- Configured a dbt Core project with the Snowflake adapter.
- Established the connection between dbt and Snowflake.
- Developed a staging model for the raw hospital readmissions data.

### 3. Role-Based Access Control
- Created a dedicated development role for team access.
- Applied warehouse, database, and schema usage permissions.
- Granted read-only access to the raw dataset.
- Kept administrative access separate from ordinary team access.

### 4. Automated Team Access Management
- Developed Python scripts to support user provisioning.
- Automated parts of the process of generating SQL statements and managing team access.
- Used a dedicated Snowflake service identity for administrative automation.

### 5. Password Reset API
- Developed a FastAPI service to support the password-reset process for the team's access portal.
- Used environment-based configuration for sensitive API settings.
- Integrated Snowflake authentication using key-pair authentication.

## Repository Structure

```text
hospital-readmission-data-pipeline/
│
├── Snowflake/
│   ├── database and warehouse creation.sql
│   ├── Load data to raw.sql
│   └── grant access.sql
│
├── Team_access_automation/
│   ├── check_snowflake_users.py
│   ├── generate_portal_keys.py
│   ├── generate_sql.py
│   ├── provision_users.py
│   ├── read_google_sheet.py
│   └── requirements.txt
│
├── hospital_readmission_pipeline/
│   ├── models/
│   │   └── staging/
│   │       └── stg_diabetic_readmissions.sql
│   ├── dbt_project.yml
│   └── README.md
│
├── portal_api.py
├── requirements.txt
└── .gitignore
```

## Project Status

**Completed and archived.**

The project reached the data infrastructure and initial transformation stage. The Snowflake environment was used to develop and test the ingestion and access-management workflows.

Further development, including a complete analytical data model, exploratory analysis, and readmission risk prediction, was not completed. The project was archived following the end of the Snowflake trial environment.

The repository documents the work completed and is not intended to represent a currently running production pipeline.

## Key Learning Outcomes

- Working with a cloud data warehouse.
- Loading and validating raw data in Snowflake.
- Configuring dbt for SQL-based data transformation.
- Implementing role-based access control.
- Automating administrative workflows with Python.
- Building API functionality with FastAPI.
- Managing project code and version control with Git and GitHub.

---

**Note:** This repository contains project code and configuration examples. Credentials, private keys, environment files, and other sensitive access information are excluded. Running the workflows requires your own appropriately configured Snowflake environment and credentials.