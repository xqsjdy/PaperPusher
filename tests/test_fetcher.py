from core.fetcher import fetch_english_papers

FAKE_XML = b'''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Test Paper One</title>
    <author><name>Alice</name></author>
    <summary>This is abstract one</summary>
    <link href="https://arxiv.org/abs/1111.1111" type="text/html"/>
  </entry>
  <entry>
    <title>Test Paper Two</title>
    <author><name>Bob</name></author>
    <summary>This is abstract two</summary>
    <link href="https://arxiv.org/abs/2222.2222" type="text/html"/>
  </entry>
</feed>'''

FAKE_XML1 = b'''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Test Paper One</title>
    <author><name>Alice</name></author>
    <summary>This is abstract one</summary>
    <link href="https://arxiv.org/abs/1111.1111"/>
  </entry>
  <entry>
    <title>Test Paper Two</title>
    <author><name>Bob</name></author>
    <summary>This is abstract two</summary>
    <link href="https://arxiv.org/abs/2222.2222"/>
  </entry>
</feed>'''

def test_fetch_english_papers_returns_papers(monkeypatch):
    def fake_get(url,timeout=20,headers=None):
        class FakeResponse:
            status_code = 200
            content = FAKE_XML
        return FakeResponse()
    monkeypatch.setattr('requests.get', fake_get)
    papers = fetch_english_papers("computer vision",2)

    assert len(papers) == 2
    assert papers[0]["title"]== "Test Paper One"
    assert papers[0]["authors"] == "Alice"
    assert papers[0]["url"] == "https://arxiv.org/abs/1111.1111"
    assert papers[0]["source"] == "arXiv"

def test_fetch_english_papers_error_status(monkeypatch):
    def fake_get(url,timeout=20,headers=None):
        class FakeResponse:
            status_code = 500
            content = FAKE_XML
        return FakeResponse()
    monkeypatch.setattr('requests.get', fake_get)
    papers = fetch_english_papers("computer vision",2)

    assert papers == []

def test_fetch_english_papers_linkerror(monkeypatch):
    def fake_get(url,timeout=20,headers=None):
        class FakeResponse:
            status_code = 200
            content = FAKE_XML1
        return FakeResponse()
    monkeypatch.setattr('requests.get', fake_get)
    papers = fetch_english_papers("computer vision",2)
    assert papers[0]["url"] == "https://arxiv.org/abs/1111.1111"

def test_fetch_english_papers_connection_error(monkeypatch):
    def fake_get(url,timeout=20,headers=None):
        class FakeResponse:
            raise ConnectionError("网络连接失败")
        return FakeResponse()
    monkeypatch.setattr('requests.get', fake_get)
    papers = fetch_english_papers("computer vision",2)
    assert papers == []
