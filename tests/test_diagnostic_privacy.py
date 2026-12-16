"""Privacy tests for diagnostic output sanitization."""

from diagnostic_client import anonymize, safe_error


def test_anonymize_removes_network_and_identity_fields():
    private_ip = "192" + ".168.100.63"
    mac = "aa" + ":bb:cc:dd:ee:ff"
    ssid = "Test" + "-Network"
    client_name = "Living" + "-Room-TV"
    serial = "SN" + "-EXAMPLE-001"

    result = anonymize(
        {
            "ip_address": private_ip,
            "mac": mac,
            "repeater_ssid_24g": ssid,
            "client_name": client_name,
            "serial_number": serial,
            "nested": [f"peer={private_ip}", f"bssid={mac}"],
        }
    )

    assert private_ip not in str(result)
    assert mac not in str(result)
    assert ssid not in str(result)
    assert client_name not in str(result)
    assert serial not in str(result)
    assert result["ip_address"] == "<redacted-ip>"
    assert result["mac"] == "<redacted-mac>"
    assert result["repeater_ssid_24g"] == "<redacted-ssid>"
    assert result["client_name"] == "<redacted-name>"
    assert result["serial_number"] == "<redacted-serial>"


def test_safe_error_removes_stok_and_ip_and_mac():
    private_ip = "10" + ".0.0.7"
    mac = "11" + ":22:33:44:55:66"
    error = safe_error(RuntimeError(f"http://{private_ip}/;stok=secret-token peer {mac}"))

    assert private_ip not in error
    assert mac not in error
    assert "secret-token" not in error
    assert "<redacted>" in error

