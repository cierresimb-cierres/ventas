# Portal de ventas — instrucciones para la actualización nocturna

Web estática (GitHub Pages). Cada usuario entra con usuario y clave; sus datos van cifrados (AES-GCM, clave derivada con PBKDF2) en `data/<hash>.json`. La base completa está cifrada en `data/base.enc` con la clave maestra. **Nunca subas datos sin cifrar, ni claves, a este repositorio (es público).** Las claves están en un archivo privado de Google Drive y se guardan fuera del repo, en `/home/claude/privado/config.json`.

Pasos (los da la tarea programada):
1. Leer el archivo de claves de Drive y guardarlo en `/home/claude/privado/config.json`.
2. Leer `data/estado.json` → `ultimo_dia` y `recibidos`.
3. Buscar en Gmail `from:notificaciones@imbvista.net subject:"DD/MM/AAAA"` para cada día pendiente, leer cada hilo entero (get_thread) y guardar en `/home/claude/privado/correos.json` una lista de `{"subject","body","date"}` con el texto plano.
   La fecha del cierre es la del campo «Fecha:» del cuerpo, no la de recepción (Peral 18 cierra a la 1:00).
4. `VENTAS_CONFIG=/home/claude/privado/config.json python3 tools/ingest.py /home/claude/privado/correos.json`
5. `VENTAS_CONFIG=/home/claude/privado/config.json python3 tools/build.py`
6. `git add -A && git commit -m "Cierres DD/MM" && git push`

Tiendas: OCM 1, Polo Sur, Tandem 1, Tandem 2, Farina, Peral 18 (en ese orden siempre). Cadena comparable = las 5 primeras.

7. Excel del mes (fuera del repo, lleva importes): `VENTAS_CONFIG=/home/claude/privado/config.json python3 tools/excel.py /home/claude/privado/excel` → subirlo a Google Drive y mandar a la papelera la versión anterior del mismo nombre (solo la que creó este proceso).

8. Correo diario (cuando el día tiene los 6 cierres, o después de las 2:00, y `correo_enviado` en data/estado.json no es ese día): `VENTAS_CONFIG=... python3 tools/correo.py /home/claude/privado/correo.html` → la 1.ª línea es el asunto. Enviarlo con Gmail send_message a cierresimb@gmail.com (htmlBody = referencia sha256 al archivo), poner `correo_enviado` = el día en data/estado.json, commit y push.
