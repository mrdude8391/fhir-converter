# fhir-converter

# Description
This converter will be able to take in `HL7` format messages and convert them to `FHIR` standard. 

# Pipeline

```
raw text  →  parse  →  structured HL7  →  map  →  FHIR resources  →  serialize/validate  →  HTTP response
(bytes)      (parse.py)                  (map/*.py)                  (fhir.resources)       (api layer)
```