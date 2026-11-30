from pathlib import Path

K8S = Path(__file__).resolve().parents[1] / "deploy" / "k8s"


def test_dashboard_is_told_where_the_other_services_are():
    """Compose defaults do not work on Kubernetes, where the page would call localhost."""
    config = (K8S / "config.yaml").read_text("utf-8")
    web = (K8S / "web.yaml").read_text("utf-8")
    assert "FOODY_BACKEND_URL: http://rag-backend:8000" in config
    assert "QWEN_BASE_URL: http://qwen:8193" in config
    assert "FOODY_ORDERING_PUBLIC_URL" in web
