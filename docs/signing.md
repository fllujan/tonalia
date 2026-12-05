# Firma de código / Code signing

Así se firma Tonalia (SPEC 10.3):

- **macOS:** las releases van firmadas con un certificado **Developer ID Application** y
  **notarizadas** por Apple, así que se abren sin avisos. La CI y las compilaciones locales usan
  una firma *ad-hoc* (`bundle.macOS.signingIdentity: "-"` en `tauri.conf.json`), necesaria para
  que Apple Silicon ejecute la app. `scripts/build_engine.py` firma uno a uno todos los binarios
  del motor (PyInstaller) y los sidecars (FFmpeg, Rubber Band) y calcula la versión mínima de
  macOS a partir de ellos.
- **Windows:** firmada con **SignPath** (gratis para código abierto, certificado de SignPath
  Foundation) cuando el repositorio tiene el secreto `SIGNPATH_API_TOKEN`; sin él, sin firma y
  SmartScreen avisa. Ver «Firma de Windows con SignPath».
- Las **actualizaciones** van siempre firmadas, con la clave propia de Tauri (minisign), que no
  depende de Apple ni de Microsoft (ver `docs/releasing.md`).

## Firma y notarización de Apple

- **Cómo funciona.** Con la variable `APPLE_SIGNING_IDENTITY` definida, `build_engine.py`:
  - firma cada binario con esa identidad, el *hardened runtime* (`--options runtime`), un sello
    de tiempo y `app/src-tauri/Entitlements.plist`;
  - escribe en `tauri.bundle.conf.json` la misma identidad, `hardenedRuntime` y los
    entitlements, para que Tauri firme la app igual.

  Si además están `APPLE_ID`, `APPLE_PASSWORD` y `APPLE_TEAM_ID`, Tauri notariza la app y grapa
  el ticket. Después, `release.yml` notariza también el `.dmg` y le grapa su ticket (con
  reintentos: en la v0.1.0 el grapado de Tauri falló en Intel mientras el ticket se propagaba),
  para que el instalador se abra sin consultar a Apple por internet. Sin la variable, todo sigue
  con la firma ad-hoc.
- **Entitlements.** Solo dos excepciones del hardened runtime, que el motor necesita: cargar sus
  librerías de Python (`cs.disable-library-validation`) y memoria ejecutable
  (`cs.allow-unsigned-executable-memory`: ctypes y PyTorch). Sin sandbox, porque Tonalia lee y
  escribe la música del usuario.
- **En GitHub** (`release.yml`): el paso «Import the Developer ID certificate» importa el `.p12`
  en un llavero temporal con una contraseña aleatoria y exporta su identidad. Necesita estos
  secretos del repositorio:
  - `APPLE_CERTIFICATE`: el `.p12` en base64. Se exporta desde *Acceso a Llaveros* → Mis
    certificados → «Developer ID Application: …» → Exportar, con una contraseña; después,
    `base64 -i certificado.p12 | gh secret set APPLE_CERTIFICATE`.
  - `APPLE_CERTIFICATE_PASSWORD`: la contraseña de ese `.p12`.
  - `APPLE_ID`: el correo de la cuenta de Apple Developer.
  - `APPLE_PASSWORD`: una contraseña de app (account.apple.com → Inicio de sesión y seguridad →
    Contraseñas de apps).
  - `APPLE_TEAM_ID`: el Team ID del certificado (entre paréntesis en su nombre).
- **En local:** `APPLE_SIGNING_IDENTITY="Developer ID Application: … (TEAMID)"
  ./scripts/build-engine.sh` y después `pnpm tauri build …` con la misma variable (y las de
  notarización si se quiere notarizar).
- **Comprobar:** `spctl -a -vv /Applications/Tonalia.app` → *source=Notarized Developer ID*.

## Firma de Windows con SignPath

[SignPath Foundation](https://signpath.org) firma gratis proyectos de código abierto: se le da el
enlace del repositorio, revisa el proyecto y, a partir de ahí, firma lo que construye la CI de
GitHub. Windows muestra **SignPath Foundation** como editor (no un nombre propio).

**Qué hace `release.yml`** (solo en Windows y solo si existe el secreto `SIGNPATH_API_TOKEN`):

1. `tauri build --no-bundle`: compila la app sin instaladores.
2. Sube `tonalia.exe` y `engine/tonalia-engine.exe` como artefacto y pide la firma a SignPath con
   la configuración `binaries` (`.signpath/artifact-configurations/binaries.xml`). Espera a que
   alguien la **apruebe en la web de SignPath** (hasta 3 horas).
3. Pone los ejecutables firmados en su sitio y hace los instaladores (`tauri bundle`), que así
   llevan dentro la app y el motor firmados.
4. Pide la firma del `-setup.exe` y el `.msi` con la configuración `installers` (segunda
   aprobación).
5. Vuelve a firmar la actualización (`tauri signer sign`) sobre el setup ya firmado: firmar
   cambia el archivo y el `.sig` anterior dejaría de valer.
6. Comprueba con `Get-AuthenticodeSignature` que los cuatro archivos tienen una firma válida.

Solo se firman nuestros ejecutables: Python, sus librerías, FFmpeg y Rubber Band son de otros
proyectos y las condiciones de SignPath Foundation no permiten firmarlos. Las condiciones también
piden que el nombre de producto y la versión coincidan; por eso el motor lleva un recurso de
versión («Tonalia», `X.Y.Z`; `scripts/build_engine.py`).

### Puesta en marcha (una sola vez)

1. **Requisitos del programa:** repositorio público con licencia OSI (AGPL-3.0 vale), sin código
   propietario, una versión ya publicada y la política de firma enlazada en la portada y en la
   página de descarga (`CODE_SIGNING_POLICY.md`, enlazada desde README, la web y Ajustes → Acerca
   de). Activa la **verificación en dos pasos** en GitHub.
2. **Solicitar:** en [signpath.org/apply](https://signpath.org/apply), con el enlace al
   repositorio (`https://github.com/fllujan/tonalia`) y a la web. La revisión es manual y puede
   tardar días o semanas.
3. **Cuando lo acepten**, en [app.signpath.io](https://app.signpath.io) (activa también allí la
   verificación en dos pasos):
   - Apunta el **Organization ID** (Settings de la organización).
   - En *Trusted Build Systems*, añade **GitHub.com** y vincúlalo al proyecto.
   - En el proyecto (su *slug*, p. ej. `tonalia`), crea dos *artifact configurations* con los
     slugs `binaries` e `installers`, pegando el contenido de los XML de `.signpath/`.
   - Apunta el *slug* de la *signing policy* (el nombre corto que muestra SignPath, p. ej. `release-signing`)
     y ponte como **aprobador**.
   - Crea un usuario de CI (*Users → Add CI user*) con permiso de *submitter* en esa política y
     genera su **API token**.
4. **En GitHub** (desde la carpeta del repo):

   ```sh
   gh secret set SIGNPATH_API_TOKEN            # pega el token
   gh variable set SIGNPATH_ORGANIZATION_ID --body "<organization id>"
   gh variable set SIGNPATH_PROJECT_SLUG --body "<slug del proyecto, p. ej. tonalia>"
   gh variable set SIGNPATH_SIGNING_POLICY_SLUG --body "<slug de la signing policy>"
   ```

### En cada versión

1. `python3 scripts/bump_version.py X.Y.Z`, commit y `git tag vX.Y.Z && git push --tags`, como
   siempre (`docs/releasing.md`).
2. Cuando el trabajo de Windows llegue a «Sign the app and the engine», entra en SignPath →
   *Signing Requests* y **aprueba** la petición. Unos minutos después llegará la de los
   instaladores: apruébala también.
3. Al acabar, el borrador de la release lleva el `.exe` y el `.msi` firmados. Para comprobarlo en
   Windows: botón derecho en el instalador → Propiedades → *Firmas digitales* → «SignPath
   Foundation».

**SmartScreen:** con la firma desaparece «editor desconocido», pero Windows puede seguir avisando
durante las primeras descargas de cada versión hasta que el archivo gana reputación.

### Alternativas de pago

- **Azure Artifact Signing** (antes *Trusted Signing*, ~10 $/mes, firma con tu nombre; revisa si
  está disponible para particulares en tu país): define `bundle.windows.signCommand`, por ejemplo
  `artifact-signing-cli -e <endpoint> -a <cuenta> -c <perfil> -d Tonalia %1`, y pasa las
  credenciales de Azure como secretos.
- **Certificado propio (OV/EV):** importa el `.pfx` en el runner y define
  `bundle.windows.certificateThumbprint`, `digestAlgorithm: "sha256"` y `timestampUrl`.

Con cualquiera de las dos, Tauri firma el ejecutable y los instaladores él solo; habría que firmar
también `engine/tonalia-engine.exe` y quitar los pasos de SignPath de `release.yml`.

## English (summary)

Releases are signed with a **Developer ID Application** certificate and **notarized** by Apple.
CI and local builds keep an **ad-hoc** signature. Setting `APPLE_SIGNING_IDENTITY` makes
`build_engine.py` sign every engine and sidecar binary with that identity, the hardened runtime,
a timestamp and `app/src-tauri/Entitlements.plist` (library validation off and unsigned executable
memory, both needed by the bundled Python). It also tells Tauri to sign the app the same way.
`APPLE_ID`, `APPLE_PASSWORD` (an app-specific password) and `APPLE_TEAM_ID` make Tauri notarize
the app. `release.yml` imports the `APPLE_CERTIFICATE` secret (base64 `.p12`, with
`APPLE_CERTIFICATE_PASSWORD`) into a throwaway keychain. **Updates are always signed** with
Tauri's own key.

**Windows** builds are signed through **SignPath** (free for open source, certificate issued to
SignPath Foundation) when the repository has the `SIGNPATH_API_TOKEN` secret and the
`SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG` and `SIGNPATH_SIGNING_POLICY_SLUG`
variables. `release.yml` builds without installers, has SignPath sign `tonalia.exe` and
`tonalia-engine.exe` (artifact configuration `binaries`), bundles the installers from the signed
files, has SignPath sign the `-setup.exe` and `.msi` (`installers`), re-creates the updater
signature over the signed setup and checks every signature. Each request waits for a manual
approval in SignPath. Only Tonalia's own executables are signed (Python, its libraries, FFmpeg
and Rubber Band are not). See `CODE_SIGNING_POLICY.md`. Without the secret, Windows builds are
unsigned as before. Paid alternatives (Azure Artifact Signing, an own OV/EV certificate) are
described in the Spanish section.
