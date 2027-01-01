"""Per-request HTTPS verification for SpaghUI downloads and update checks."""
import ssl
import sys


def https_context():
    # Windows can build a valid alternate chain when OpenSSL selects an
    # expired intermediate. Keep this local to SpaghUI, including redirects.
    if sys.platform == "win32":
        try:
            import truststore
        except ModuleNotFoundError as exc:
            if exc.name != "truststore":
                raise
            # The lightweight updater can run before dependencies are installed.
        else:
            return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    return ssl.create_default_context()
