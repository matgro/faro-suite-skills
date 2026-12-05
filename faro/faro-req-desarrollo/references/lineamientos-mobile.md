# Lineamientos de desarrollo mobile

## Uso y edición

Leer este archivo junto con los lineamientos comunes y los [lineamientos de frontend](lineamientos-frontend.md) cuando el componente a modificar sea una aplicación móvil. El usuario puede editar estas reglas sin cambiar `SKILL.md`; el agente sólo las modifica por pedido explícito.

Confirmar la plataforma con evidencia: `context/architecture-mobile.md`, `package.json` y su lockfile, `app.json` o `app.config.*`, `eas.json`, y los proyectos nativos `android/` e `ios/` cuando existan. Las secciones generales aplican a cualquier app móvil; las de React Native y Expo sólo si esas dependencias están declaradas. No asumir Expo por ver React Native, ni un flujo administrado por Expo si hay proyectos nativos versionados. Para Flutter, Kotlin o Swift, aplicar las secciones generales y las instrucciones locales, indicando que no hay guía específica.

Las APIs, permisos y configuraciones dependen de la versión del SDK y de cada sistema operativo: comprobarlos en la documentación oficial de la versión del proyecto antes de usarlos. No actualizar el SDK, React Native ni dependencias nativas para habilitar una API de esta guía.

## General para cualquier app móvil

### Seguridad y datos

- Todo lo que se empaqueta en la app es inspeccionable: código, configuración y variables de build. No incluir secretos, credenciales privilegiadas ni claves de servicios que deban quedar en el backend.
- Guardar tokens y datos sensibles sólo en el almacenamiento seguro del sistema (Keychain, Keystore o su abstracción adoptada). El almacenamiento clave-valor común no está cifrado: usarlo sólo para preferencias y datos no sensibles.
- No registrar tokens, datos personales ni respuestas completas en logs, reportes de errores o analítica.
- Validar los parámetros de deep links y notificaciones como entrada no confiable. Un enlace nunca autoriza una acción por sí mismo ni salta la autenticación.
- Usar HTTPS. No desactivar la validación de certificados ni agregar excepciones de transporte inseguro para que una llamada funcione.

### Permisos

- Pedir cada permiso en el momento en que la función lo necesita, con el texto de propósito que exige la plataforma, nunca todos al arrancar.
- Manejar los tres resultados: concedido, denegado y denegado de forma permanente (ofrecer ir a la configuración del sistema). La app sigue siendo usable sin el permiso donde la función lo admita.
- Declarar en los manifiestos sólo los permisos que la funcionalidad usa. Agregar o quitar un permiso es un cambio visible en las tiendas: requiere autorización y registro en la evidencia.

### Red y conectividad

- Usar el cliente tipado de la app, con timeout y cancelación al desmontar o al salir de la pantalla.
- Considerar sin conexión y conexión intermitente como estados normales: mostrar el estado, no perder lo que el usuario ingresó y no reintentar sin límite. No repetir automáticamente operaciones no idempotentes.
- La app puede pasar a segundo plano o cerrarse en cualquier momento: no dejar una operación a medias sin forma de retomarla o informarla.

### Ciclo de vida, rendimiento y experiencia

- Liberar suscripciones, listeners, temporizadores y sensores al desmontar o al pasar a segundo plano cuando la función no los necesita.
- Listas largas con el componente virtualizado de la plataforma y una clave estable por elemento. No renderizar colecciones completas dentro de un scroll.
- Medir en un dispositivo o build de release antes de optimizar; el modo desarrollo no representa el rendimiento real.
- Respetar áreas seguras, teclado en pantalla, orientación declarada, modo oscuro si la app lo soporta y tamaño de texto del sistema. Los controles tienen etiquetas de accesibilidad y áreas táctiles suficientes.

### Versión, builds y distribución

- Aplicar [Versionado de aplicaciones](../../references/application-versioning.md): versión visible y número de build desde su fuente única; no editar a mano archivos generados.
- No firmar, construir para tiendas, publicar ni enviar actualizaciones remotas sin la ruta `faro-entrega` y su autorización.
- Una actualización remota del código JavaScript (OTA) sólo puede llevar cambios compatibles con el binario instalado. Un cambio nativo (dependencia nativa, permiso, configuración de plataforma) requiere un build nuevo; registrar cuál de los dos exige la tarea.

## React Native

- TypeScript estricto cuando el proyecto lo usa: sin `any`, sin aserciones de no nulo (`!`) ni `as` para ocultar casos no tratados, y sin desactivar reglas del compilador o del linter para que compile.
- Componentes funcionales con hooks, salvo convención distinta del repositorio. Respetar las reglas de hooks: llamarlos siempre en el mismo orden y declarar dependencias completas en `useEffect`, `useMemo` y `useCallback`.
- Un efecto que inicia trabajo asíncrono devuelve su limpieza: cancela la petición o ignora el resultado si el componente se desmontó o la entrada cambió.
- `FlatList`/`SectionList` (o la lista virtualizada adoptada) con `keyExtractor` estable, nunca el índice cuando los elementos pueden moverse. No anidar listas virtualizadas en la misma dirección dentro de un `ScrollView`.
- Estilos con el mecanismo adoptado (`StyleSheet`, tema o librería de estilos del proyecto); no mezclar un sistema nuevo. Valores de color, espaciado y tipografía desde el tema, no literales sueltos.
- Código específico de plataforma con `Platform` o archivos `.ios.*`/`.android.*` según la convención local; probar ambas plataformas cuando el cambio las afecte.
- Navegación con la librería adoptada; los parámetros de ruta son datos de entrada y se validan. No pasar funciones ni objetos no serializables por parámetros de navegación.
- Estado global sólo con el mecanismo que el proyecto ya usa. No agregar otra librería de estado o de datos remotos sin la confirmación que exigen los lineamientos comunes para dependencias.
- No agregar módulos nativos ni editar `android/` e `ios/` a mano si el proyecto los genera; un módulo nativo nuevo es una dependencia y un cambio de build.

## Expo

- Respetar el flujo del proyecto: administrado con prebuild (proyectos nativos generados) o con proyectos nativos versionados. En el primero, los cambios nativos se hacen por configuración y config plugins, no editando las carpetas generadas.
- Instalar dependencias con el comando que alinea versiones con el SDK del proyecto (`npx expo install`) en lugar de elegir versiones a mano.
- Las variables públicas de Expo (prefijo `EXPO_PUBLIC_`) y la sección `extra` de la configuración se incluyen en el bundle: nunca contienen secretos.
- Tokens y credenciales con `expo-secure-store` o el almacenamiento seguro adoptado; `AsyncStorage` sólo para datos no sensibles.
- Para actualizaciones remotas (`expo-updates`), respetar la política de `runtimeVersion` del proyecto; un cambio nativo exige un build nuevo con EAS u otro mecanismo adoptado.
- No crear perfiles de EAS, cambiar `eas.json`, credenciales o identificadores de la app sin autorización explícita.

## Pruebas y comprobaciones

- Aplicar el ciclo TDD de los lineamientos comunes con el runner y las librerías del repositorio (por ejemplo Jest y Testing Library si existen). No instalar Detox, Maestro u otras herramientas E2E sin autorización.
- Probar comportamiento visible: estados de carga, vacío, error y sin conexión; permiso concedido y denegado; cancelación al desmontar; envío repetido de formularios.
- Simular red y módulos nativos sólo en el límite (cliente HTTP, almacenamiento, permisos). Los mocks no acreditan comportamiento en dispositivo.
- Obtener los comandos de tipos, lint, pruebas y build de `package.json`, la documentación o la CI. Ejecutar sólo lo disponible y registrar lo ejecutado.
- Declarar como no verificado lo que no se ejecutó en un dispositivo o emulador de cada plataforma afectada (cámara, notificaciones, deep links, segundo plano, rendimiento). Compilar o pasar pruebas unitarias no prueba la app en un dispositivo.

## Procedencia

Base propia de FARO, alineada con `faro-arq-mobile`, `application-versioning.md` y los lineamientos comunes y de frontend. No deriva de NZT ni presupone versiones de React Native, Expo o sistemas operativos.
