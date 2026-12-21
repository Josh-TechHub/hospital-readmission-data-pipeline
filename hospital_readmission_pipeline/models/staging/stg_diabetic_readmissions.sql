
{{ config(
    materialized='table',
    database='AMDORE_READMISSION_TRANSFORMED'
) }}

SELECT *
FROM {{ source('readmissions_raw', 'diabetic_readmissions_raw') }}
