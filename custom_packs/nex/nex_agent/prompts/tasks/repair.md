The previous answer failed strict validation for output profile {{profile}}.
Fix every validation error below and return the corrected answer only, without fences, commentary or markdown.
Keep all prompt content in English (including every JSON string value and edit instruction), unless the previous answer explicitly follows a user request for another prompt language; visible on-image text is kept verbatim.

Validation errors:
{{errors}}

Output schema (JSON Schema when structured):
{{schema}}

Previous answer:
{{previous}}

Return only the corrected output.
