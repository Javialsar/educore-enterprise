# Advanced Institutional Templates Domain

## Objetivo
Permitir que cada institución cargue su formato DOCX real, mapee campos de EduCore AI y genere planificaciones respetando su identidad documental.

## Marcadores soportados
Los marcadores se escriben como `{{campo}}`. Ejemplos: `{{institution_name}}`, `{{teacher_name}}`, `{{subject}}`, `{{grade}}`, `{{skill}}`, `{{indicator}}`, `{{strategies}}`, `{{resources}}`, `{{assessment}}`.

## Flujo
1. El administrador carga un DOCX.
2. EduCore descubre los marcadores.
3. Se configura el mapeo y las firmas.
4. La plantilla se activa.
5. El docente exporta la planificación con el formato institucional.

## Seguridad
- Máximo 8 MB por DOCX.
- Validación estructural ZIP/OpenXML.
- Aislamiento por institución.
- Solo roles administrativos pueden gestionar plantillas.
