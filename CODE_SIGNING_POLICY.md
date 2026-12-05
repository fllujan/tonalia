# Code signing policy / Política de firma de código

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by
[SignPath Foundation](https://signpath.org).

## English

Tonalia's Windows releases (the app `tonalia.exe`, its analysis engine `tonalia-engine.exe`, the
`-setup.exe` installer and the `.msi` installer) are signed with a certificate issued to
SignPath Foundation. Windows shows **SignPath Foundation** as the publisher.

- **What is signed:** only files built from this repository
  ([github.com/fllujan/tonalia](https://github.com/fllujan/tonalia)) by its GitHub Actions
  release workflow (`.github/workflows/release.yml`), on GitHub-hosted runners, from a version
  tag. Nothing built on a personal computer is ever signed.
- **What is not signed:** third-party components shipped with Tonalia keep the signature their
  own projects give them, or none: the Python runtime and its libraries inside the engine, FFmpeg
  and Rubber Band. Their licences are listed in Settings → About → Third-party licences.
- **Approval:** every signing request is approved by hand in SignPath by an approver.
- **macOS** releases are signed with an Apple Developer ID and notarized by Apple; that is not
  part of this policy.

### Team roles

| Role | Members |
|---|---|
| Committers and reviewers | [fllujan](https://github.com/fllujan) |
| Approvers | [fllujan](https://github.com/fllujan) |

Changes from people outside the team are reviewed by a committer before they are merged. All team
members use multi-factor authentication on GitHub and on SignPath.

### Privacy policy

Tonalia analyses your music on your computer. It has no accounts and no telemetry, and it never
sends your music, your library or any information about you anywhere. It only connects to the
internet to:

- check GitHub Releases for a new version of Tonalia (Settings → Updates; it can be switched off);
- download the stem separation models, the first time you ask to separate stems;
- download the optional GPU acceleration for Windows, only when you ask for it in Settings.

Otherwise, this program will not transfer any information to other networked systems unless
specifically requested by the user or the person installing or operating it.

## Español

Las versiones de Tonalia para Windows (la app `tonalia.exe`, su motor de análisis
`tonalia-engine.exe`, el instalador `-setup.exe` y el instalador `.msi`) van firmadas con un
certificado emitido a SignPath Foundation. Windows muestra **SignPath Foundation** como editor.

- **Qué se firma:** solo lo que construye desde este repositorio el flujo de publicación de GitHub
  Actions (`.github/workflows/release.yml`), en máquinas de GitHub y a partir de una etiqueta de
  versión. Nunca se firma nada compilado en un ordenador personal.
- **Qué no se firma:** los componentes de terceros que acompañan a Tonalia conservan la firma que
  les dan sus proyectos, o ninguna: Python y sus librerías dentro del motor, FFmpeg y Rubber Band.
  Sus licencias están en Ajustes → Acerca de → Licencias de terceros.
- **Aprobación:** cada petición de firma la aprueba a mano en SignPath una persona aprobadora.
- Las versiones de **macOS** van firmadas con un Developer ID de Apple y notarizadas por Apple; eso
  no forma parte de esta política.

### Papeles del equipo

| Papel | Personas |
|---|---|
| Autores y revisores | [fllujan](https://github.com/fllujan) |
| Aprobadores | [fllujan](https://github.com/fllujan) |

Los cambios de personas ajenas al equipo los revisa un autor antes de integrarlos. Todo el equipo
usa autenticación en dos pasos en GitHub y en SignPath.

### Política de privacidad

Tonalia analiza tu música en tu ordenador. No tiene cuentas ni telemetría, y nunca envía tu música,
tu biblioteca ni ningún dato tuyo a ningún sitio. Solo se conecta a internet para:

- buscar en GitHub Releases si hay una versión nueva (Ajustes → Actualizaciones; se puede
  desactivar);
- descargar los modelos de separación de stems, la primera vez que pides separar;
- descargar la aceleración por GPU opcional de Windows, solo si la pides en Ajustes.

Fuera de eso, este programa no transmite ninguna información a otros sistemas de la red salvo que
lo pida expresamente la persona que lo usa o lo instala.
