# Fase 2 - Operacion de Logs de Seguridad

## Alcance
Este documento cubre los controles operativos que no se resuelven solo con codigo de aplicacion:
- almacenamiento WORM / append-only
- retencion minima de 24 meses
- respaldo geograficamente separado

## Politica requerida
1. Retencion: 24 meses para `auditoria.log`, `seguridad.log` y exportes firmados.
2. Inmutabilidad: bucket o volumen con modo WORM (Object Lock Compliance) o append-only firmado.
3. Replica geografica: copia automatica en segunda region.

## Recomendacion tecnica minima
1. Export diario de eventos en JSONL comprimido (`.jsonl.gz`).
2. Firma del archivo con clave institucional (`.sig`).
3. Publicacion de `manifest.json` con hash SHA-256 de cada paquete.
4. Carga de los tres artefactos a almacenamiento inmutable.

## Tareas operativas
1. Programar `python manage.py verificar_cumplimiento_logs` cada dia.
2. Configurar alarma si hay salida `FAIL` o `HASH_CHAIN_GAP`.
3. Auditar mensualmente evidencia de replica y restauracion.

## Evidencia de cumplimiento esperada
1. Historial de ejecuciones del job diario.
2. Inventario de objetos con retencion activa.
3. Registro de restauracion de prueba trimestral.
