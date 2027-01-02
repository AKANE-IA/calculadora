# Microsoft Store packaging

This directory builds and verifies the MSIX package for AKANE Calculator. It reuses the verified Windows executable and license notices produced by `desktop/build.ps1`.

```powershell
powershell -ExecutionPolicy RemoteSigned -File desktop\build.ps1
powershell -ExecutionPolicy RemoteSigned -File desktop\store\build-store.ps1
```

The Store build downloads a pinned Microsoft Windows SDK BuildTools package from NuGet into the ignored build directory and validates its hash and the Microsoft signatures on MakeAppx and MakePri. It does not install the SDK globally. The output is an unsigned MSIX for Microsoft Store submission, not for direct installation. Do not sideload it or change Windows security settings to install it.

The script validates package identity, architecture, capabilities, assets, payload hashes, original license notices and MakeAppx unpack output. The app itself has no network connections or telemetry. See the [Privacy Policy](https://akane-ia.github.io/calculadora/privacy.html).
