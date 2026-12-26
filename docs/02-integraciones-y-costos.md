# 02 — Integraciones y costos

## Resumen
La v1 de SatAg tiene costo cero: Earth Engine en uso no comercial, datos Sentinel-2 abiertos y herramientas gratuitas. Ninguna integración paga se activa sin decisión explícita.

| Integración | Uso en SatAg | Costo | Condición |
|---|---|---|---|
| Google Earth Engine | Imágenes, máscara de nubes, NDVI | Gratis | Uso no comercial |
| Copernicus Sentinel-2 | Fuente de las imágenes (vía Earth Engine) | Gratis | Licencia abierta con atribución |
| Google Cloud (proyecto) | Contenedor del proyecto de Earth Engine | Gratis | Sin cuenta de facturación |
| EOxCloudless 2025 | Fondo satelital del mapa | Gratis | Uso no comercial, con atribución (CC BY-NC-SA 4.0) |
| OpenStreetMap | Fondo alternativo del mapa | Gratis | Atribución y uso moderado |
| GitHub + GitHub Actions | Repositorio, CI y worker de la demo | Gratis | Repositorio público |
| Render | Página y API de la demo | Gratis | Plan gratuito, con topes mensuales |
| Neon | Base de la demo | Gratis | Plan gratuito, con topes mensuales |

## Google Earth Engine

### Uso no comercial
- Earth Engine es gratis para uso no comercial; el uso comercial requiere un plan pago.
- SatAg califica como **uso individual no comercial** (proyecto de portfolio).
- **Pasa a ser comercial** si se cobra por el servicio o por los datos generados, o si se usa para desarrollar un producto comercial. En ese caso hay que migrar a un plan pago antes de seguir: no se hace sin decisión explícita.
- Google verifica los proyectos no comerciales y pide reverificarlos periódicamente.

### Cuotas
- Desde el 27/04/2026 los proyectos no comerciales tienen niveles con un límite mensual de cómputo en **EECU-horas** (unidad de procesamiento de Earth Engine):

| Nivel | EECU-horas/mes | Requisito |
|---|---|---|
| Community (por defecto) | 150 | Ninguno |
| Contributor | 1.000 | Cuenta de facturación activa (el uso no comercial no se cobra) |
| Partner | Hasta 100.000 | Solicitud aprobada |

- El límite es "blando": al superarlo, el proyecto pasa a modo restringido (sigue funcionando, más lento). Se reinicia el día 1 de cada mes.
- **SatAg usa el nivel Community.** Un lote de ~90 ha es un cálculo chico; el consumo real se ve en la consola de Earth Engine y todavía no se anotó acá.
- No se pasa a Contributor sin decisión explícita, porque requiere asociar una cuenta de facturación al proyecto.

### Credenciales
- Desarrollo: credenciales de usuario (`earthengine authenticate`), guardadas en el perfil del usuario, fuera del repositorio.
- Docker: cuenta de servicio del proyecto, que ya está registrado en Earth Engine: no necesita un registro propio. Su clave JSON se guarda fuera del repositorio, su ruta va en `EE_CLAVE_JSON` y se monta como secreto.
- Roles de la cuenta en IAM, y ninguno más:
  - **Earth Engine Resource Viewer** (`roles/earthengine.viewer`): leer imágenes y calcular.
  - **Service Usage Consumer** (`roles/serviceusage.serviceUsageConsumer`): usar el proyecto en las consultas.
- Si la clave se filtra: borrarla en la consola (Cuentas de servicio, Claves) y crear otra.

## Copernicus Sentinel-2
- Datos abiertos y gratuitos de la Unión Europea (programa Copernicus).
- Atribución en informes y en la interfaz: "Contiene datos modificados de Copernicus Sentinel [año]".

## Fondos del mapa
- **EOxCloudless 2025** (EOX): mosaico sin nubes hecho con imágenes Sentinel-2 de 2025. Es solo una referencia visual: no se usa en ningún cálculo.
- Su licencia no permite uso comercial. Si SatAg pasara a ser comercial, hay que cambiarlo, igual que el plan de Earth Engine.
- **OpenStreetMap:** calles y localidades, con sus servidores públicos.
- Los dos son servicios gratuitos sin garantía de disponibilidad. La atribución de cada uno se ve en una esquina del mapa.

## Hosting de la demo
Topes de los planes gratuitos, consultados el 2026-12-26:

| Servicio | Tope | Al superarlo |
|---|---|---|
| Render, API | 750 horas por mes entre todos los servicios del espacio de trabajo; 0,1 CPU y 512 MB; se duerme a los 15 minutos sin uso | Se suspende hasta el mes siguiente |
| Render, transferencia | La cantidad incluida se ve en su panel | Sin medio de pago cargado, se suspende; **con uno cargado, se cobra** |
| Neon | 1 GB, 100 horas de cómputo y 5 GB de transferencia por mes; se apaga a los 5 minutos sin uso | Se suspende o deja de aceptar datos nuevos; no se borra nada |
| GitHub Actions | Sin tope en repositorios públicos con las máquinas estándar | — |

- Para que el costo sea cero en cualquier caso, no hay que cargar un medio de pago en Render.
- Los secretos se cargan en cada servicio y nunca en el repositorio: la conexión a la base en Render, y la clave de Earth Engine, el proyecto y la conexión a la base en los secretos de GitHub.

## Riesgos
| Riesgo | Mitigación |
|---|---|
| Superar la cuota Community | Consultas agrupadas (D16), procesamiento solo del área del lote, seguimiento del consumo en la consola. |
| Cambios en las condiciones de Earth Engine | Revisar esta sección al cerrar cada etapa. |
| Un fondo del mapa deja de responder | Se puede cambiar al otro desde el mapa; los lotes y el NDVI no dependen de ellos. |
| Cambian los planes gratuitos del hosting | El sistema completo se levanta igual en cualquier equipo con Docker Compose. |
| Clave de cuenta de servicio expuesta | `.gitignore` + secreto montado + `.env.example` sin valores reales. |

## Fuentes (consultadas el 2026-11-30)
- [Earth Engine Noncommercial Tiers](https://developers.google.com/earth-engine/guides/noncommercial_tiers)
- [Earth Engine — Noncommercial](https://earthengine.google.com/noncommercial/)
- [Google Earth Engine pricing](https://cloud.google.com/earth-engine/pricing)
- [Earth Engine quotas](https://developers.google.com/earth-engine/guides/usage)

Consultadas el 2026-12-25:
- [Earth Engine: cuentas de servicio](https://developers.google.com/earth-engine/guides/service_account)
- [Earth Engine: control de acceso](https://developers.google.com/earth-engine/guides/access_control)
- [Permisos de los roles de Earth Engine](https://docs.cloud.google.com/iam/docs/roles-permissions/earthengine)
- [EOxCloudless: licencia no comercial](https://cloudless.eox.at/license-non-commercial)
