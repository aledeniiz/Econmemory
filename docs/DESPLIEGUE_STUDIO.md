# EconMemory Studio — defensa y acceso HTTPS

El motor C20-UAX no se toca. Studio es una interfaz y una puerta de acceso separadas. La forma recomendada para la defensa es **Python en el ordenador del autor y un Quick Tunnel HTTPS temporal cuando haga falta acceso remoto**. Los visitantes no instalan nada: abren el enlace en su navegador. El snapshot no se sube a una plataforma pública. No se contrata ningún servicio.

## Decisión de infraestructura (17-12-2026)

| Oferta | Restricción | Decisión |
|---|---|---|
| GitHub Pages | Solo contenido estático; no ejecuta Python/SQLite | Código y documentación, no backend |
| Hugging Face Spaces | CPU Basic 2 vCPU/16 GB/50 GB no persistente, pero la documentación actual exige plan de pago para crear espacios de cómputo Gradio/Docker | Descartado por presupuesto |
| Render Free | 512 MB RAM, sistema de archivos efímero, suspensión tras inactividad y límites de tráfico saliente | No garantizar esta carga ni persistencia del snapshot |
| Cloudflare Workers Free | 128 MB de memoria, no ejecuta este servidor Python/SQLite sin reescritura | Descartado |
| Cloudflare Quick Tunnel | Gratuito, sin cuenta ni dominio; URL temporal, solo pruebas/desarrollo, sin disponibilidad garantizada | Elegido para demostración temporal; alternativa local |
| Equipo del autor | Python y disco ya disponibles; requiere ordenador encendido y conexión | Motor y almacenamiento privados |

Fuentes oficiales: [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site), [Hugging Face](https://huggingface.co/docs/hub/en/spaces-overview), [Render gratuito](https://render.com/docs/free), [precios Render](https://render.com/pricing), [Workers](https://developers.cloudflare.com/workers/platform/limits/), [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [descarga oficial](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/).
La infraestructura tiene coste monetario nuevo de 0 € utilizando el ordenador existente y Quick Tunnel. Electricidad, Internet y ordenador son recursos preexistentes; la API factura aparte. No es un alojamiento permanente gratuito con SLA.

## Inicio en Windows (ordenador anfitrión)
1. Extraer el paquete académico Studio completo. Instalar Python 3.11 o 3.12 si no está disponible.
2. Doble clic en `INICIAR_ECONMEMORY.cmd`. Se prepara un entorno virtual y se instalan dependencias si es la primera vez.
3. Elegir modo 1 HTTPS temporal o modo 2 local. Para Windows x64, si no existe cloudflared, el lanzador ofrece descargar el binario oficial fijado a 2026.12.1 y compara su SHA-256 con el binario oficial descargado durante esta preparación. En otros sistemas, instalar cloudflared desde la documentación oficial.
4. Elegir presupuesto estimado (0,10 USD por defecto) y número máximo de preguntas (12). Introducir usuario, contraseña privada de al menos 12 caracteres y clave API **en el terminal local**, nunca por chat ni GitHub.
5. Abrir la URL HTTPS impresa tras confirmar conexión, o http://127.0.0.1:8766. Si el túnel no se puede conectar, se mantiene acceso local. El profesor usa usuario/contraseña para acceder. No entregar la clave API.
6. Cerrar el proceso con Ctrl+C: se detienen el servidor y el túnel. La URL deja de funcionar. No dejar abierto el ordenador sin supervisión.

También se puede ejecutar manualmente desde la raíz:
```bash
python -m pip install -r requirements.txt
python studio_server.py --budget 0.10 --max-queries 12 --online
# Alternativa local
python studio_server.py --budget 0.10 --max-queries 12
```
Desde GitHub: restaurar primero el snapshot mediante `python restaurar_snapshot.py RUTA_AL_PAQUETE/EconMemory_C20_UAX_Entrega.zip`. La interfaz Studio no modifica los archivos del manifiesto FREEZE. Se puede usar el notebook anterior como alternativa académica.

## Seguridad y alcance
- El backend escucha exclusivamente en 127.0.0.1. Solo admite el host de loopback y el host HTTPS exacto asignado por cloudflared. Las peticiones POST JSON exigen el origen exacto; no se habilita CORS.
- Contraseña con derivación PBKDF2-HMAC-SHA256, sal aleatoria, token de sesión aleatorio en cookie HttpOnly/SameSite Strict; Secure para el host HTTPS; caducidad 4 horas. Una sesión activa por cuenta (nuevo login revoca la anterior). Ruta de datos/Excel requiere sesión. Tras 8 intentos fallidos se limita el acceso durante 5 minutos.
- La clave pasa directamente al motor y a la API; no se envía al navegador ni se escribe en la sesión. Las trazas del motor sí contienen evidencias y preguntas y permanecen locales en results/studio; no subirlas. El servidor guarda los intentos antes de llamar y usa el límite presupuestario existente. El coste estimado se basa en tarifas heredadas y no garantiza facturación; comprobar saldo, tarifas y límites de la cuenta.
- Quick Tunnel utiliza la red de Cloudflare para transportar las peticiones y respuestas cifradas hasta su borde. El servicio/usuario autorizado puede ver las respuestas; no se expone el snapshot como archivo descargable. No se diseñó para producción multiusuario ni disponibilidad 24/7. No compartir públicamente el enlace ni el usuario/contraseña, utilizarlo solo para la defensa.
- El checkpoint persiste el gasto y contador entre reinicios. No se reinician automáticamente. Para una nueva sesión de ensayo con presupuesto autorizado, pasar --session con un fichero nuevo. Evitar duplicar presupuestos.
- Render Markdown seguro mediante DOM (sin HTML del LLM): títulos, negrita, listas, tablas, referencias y código inline. Fórmulas simples con MathML y rótulos de operaciones, no renderizador LaTeX integral. Gráficos interactivos con tabla completa y primeras 40 observaciones en gráfico; referencias consultables, temas claro/oscuro.
- La interfaz solo publica lo que devuelve C20-UAX y conserva su abstención. Sin clave, modo recuperación local explícito y ninguna respuesta generativa.

## Validación efectuada
Se verificó la integridad de 403 archivos congelados y se pasó la nueva prueba HTTP real de autenticación, rechazo anónimo y de origen/host externo, cookie, cuota de consultas, recuperación local sin API, Excel y cierre de sesión. El backend se ejecutó sin consumir API. El binario cloudflared oficial se descargó y asignó una URL temporal en el entorno de ejecución, pero la petición HTTPS exterior fue bloqueada (HTTP 405 de la pasarela del entorno); la prueba de extremo a extremo desde Internet no se pudo completar y el túnel de prueba se cerró. El navegador Chromium local no estaba instalado; el intento de instalación Playwright recibió HTTP 403. No se generan capturas ficticias. Pendientes: abrir el enlace desde tu ordenador/móvil y ejecutar cinco preguntas con la clave autorizada, revisar referencias y exportar.
