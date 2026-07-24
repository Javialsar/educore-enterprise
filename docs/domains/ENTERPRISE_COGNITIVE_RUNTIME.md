# Enterprise Cognitive Runtime

El runtime coordina contexto, compilación de prompts, proveedor, skills, validación y trazabilidad.

## Flujo

1. Construir contexto institucional y de sesión.
2. Compilar prompt versionado.
3. Ejecutar proveedor configurado.
4. Ejecutar skills reutilizables.
5. Validar calidad.
6. Persistir ejecución y auditoría.
7. Devolver resultado estructurado y trace explicable.

## Invariantes

- El tenant se obtiene del usuario autenticado.
- La sesión y el agente deben pertenecer a la misma institución.
- Los textos curriculares aportados no se sustituyen por códigos inventados.
- Una ejecución por debajo del umbral configurado se marca como fallida.
- El trace no contiene secretos de configuración.
