# Empower ElektroBank for Home Assistant

An unofficial, read-only Home Assistant integration for an Empower ElektroBank
on the same local network.

It exposes battery state of charge, house power, solar power, battery power,
grid power, and battery mode. Configuration is visual, and an existing entry
can scan its current private `/24` network to find a changed device address.

## Install with HACS

1. In HACS, open **Integrations**.
2. Add `https://github.com/Automatify-Pty-Ltd/home-assistant-empower-elektrobank`
   as a custom repository with category **Integration**.
3. Install **Empower ElektroBank** and restart Home Assistant.
4. Open **Settings → Devices & services → Add integration** and search for
   **Empower ElektroBank**.

For a manual installation, copy `custom_components/empower_elektrobank` into
the matching directory under your Home Assistant configuration and restart.

## Privacy and scope

- Local, read-only polling; no control commands are implemented.
- No telemetry is sent to Automatify.
- Credentials remain in the Home Assistant config entry.
- Automatic discovery is deliberately limited to the private `/24` containing
  the entry's existing IPv4 address.
- Empower's cloud/app API is intentionally not included. Experimental cloud
  research is not distributed by this repository.

## Disclaimer

This is an independent community project. It is not affiliated with, endorsed
by, sponsored by, or supported by Empower Energy. Empower and ElektroBank are
trademarks of their respective owners. Use is at your own risk and may depend
on device firmware behavior that can change without notice.

## License

[MIT](LICENSE)
