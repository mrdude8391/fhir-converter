# fhir-converter

# Description
A REST API that takes in `HL7` format messages and convert them to `FHIR` standard, saves the attempts in SQL and runs on AWS. 

# Main Features
- HTTP REST API Endpoints
- Convert an HL7 message to an FHIR Message
- Save the messages into a database
- Get message history


# Pipeline
HTTP POST (Raw HL7 text)
- Parse into HL7 Object
- Validate if the object is supported or not
- Map the HL7 object to a FHIR resource object
- Build FHIR bundle from the mapped resources
- Store the input, output, status, error, timestamp of the conversion event
- Respond with bundle or error

# Endpoints

|http   |path       |Action         |description    |
|-------|-------    |---------------|---------------|
|POST   |/convert   |Create a new conversion| Convert HL7 to FHIR and save the message to database|
|GET    |/messages  |List message history | Return all previous messages|

# Message Types
## HL7
```
MSH|^~\&|HIS_APP|TORONTO_GEN|FHIR_CONV|MY_ORG|20261204103000||ADT^A01^ADT_A01|MSG00001|P|2.5.1
EVN|A01|20261204103000
PID|1||123456^^^HOSP^MR||Doe^Jane^Marie||19850315|F|||123 Queen St W^^Toronto^ON^M5H 2N2^CA||(416)555-0123
PV1|1|I|4W^401^B^HOSP||||1234^Smith^John^^^Dr|||MED|||||||||V0001
```

The structure goes four levels deep:

|Level	|Separator  |Example    |
|----   |----       |----       |
|Segment|	new line (`\r` in real HL7)|	PID = patient info|
|Field	| `\|` |	PID-5 = Doe^Jane^Marie (name)|
|Component|	`^`|	PID-5.1 = Doe (family name)|
|Repetition|	`~`|	used when a field holds several values, like two phone numbers|

The `^~\&` right after `MSH|` declares which characters are the separators. One quirk to know: the `|` right after MSH counts as MSH-1, so the encoding characters are MSH-2 and the message type ends up at MSH-9.

After parsing with library

```python
message = {
    "MSH": [[...]],
    "PID": [[
        "1",                                          # PID-1  set ID
        "",                                           # PID-2  (unused)
        [["123456", "", "", "HOSP", "MR"]],           # PID-3  identifiers
        "",                                           # PID-4
        [["Doe", "Jane", "Marie"]],                   # PID-5  name
        "",                                           # PID-6
        "19850315",                                   # PID-7  birth date
        "F",                                          # PID-8  sex
        # ...
    ]],
    "PV1": [[...]],
}
```

## FHIR
The same message with FHIR
```json
{
  "resourceType": "Bundle",
  "type": "transaction",
  "entry": [
    {
      "fullUrl": "urn:uuid:8f3c0a2e-1111-4a1b-9c1d-000000000001",
      "resource": {
        "resourceType": "Patient",
        "identifier": [{
          "type": { "coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
            "code": "MR"
          }]},
          "system": "urn:oid:hosp",
          "value": "123456"
        }],
        "name": [{ "family": "Doe", "given": ["Jane", "Marie"] }],
        "gender": "female",
        "birthDate": "1985-03-15",
        "address": [{
          "line": ["123 Queen St W"],
          "city": "Toronto",
          "state": "ON",
          "postalCode": "M5H 2N2",
          "country": "CA"
        }],
        "telecom": [{ "system": "phone", "value": "(416)555-0123", "use": "home" }]
      },
      "request": { "method": "POST", "url": "Patient" }
    },
    {
      "fullUrl": "urn:uuid:8f3c0a2e-1111-4a1b-9c1d-000000000002",
      "resource": {
        "resourceType": "Encounter",
        "status": "in-progress",
        "class": {
          "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
          "code": "IMP",
          "display": "inpatient encounter"
        },
        "identifier": [{ "value": "V0001" }],
        "subject": { "reference": "urn:uuid:8f3c0a2e-1111-4a1b-9c1d-000000000001" },
        "participant": [{ "individual": { "display": "Dr John Smith" } }],
        "location": [{ "location": { "display": "4W 401-B" } }]
      },
      "request": { "method": "POST", "url": "Encounter" }
    }
  ]
}
```