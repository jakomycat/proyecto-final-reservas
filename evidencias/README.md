# Evidencias

La evidencia de cierre de cada tarea está descrita en `TASKS.md` y es verificable dentro del repo:

- **Comandos** que cualquiera puede repetir en el Codespace (`bash scripts/verificar_entorno.sh`,
  `bash scripts/revisar_secretos.sh`, `python scripts/probar_contrato.py ...`).
- **Pruebas automáticas** de `tests/` (`python -m pytest -v`), que también corren en GitHub Actions en cada PR.
- **Nodos** de `n8n/workflow.json` y la pestaña *Executions* de n8n.
- La **matriz de verificación** de `SPEC.md` §6, que relaciona cada criterio de aceptación con su prueba.

En esta carpeta queda solo el artefacto de ejemplo:

| Archivo | Qué es |
| --- | --- |
| `I3-T3_comprobante.pdf` | Comprobante generado por `app/comprobante.py` con datos ficticios |
