import urllib.parse
import xml.etree.ElementTree as ET
import requests


def fetch_english_papers(keyword, count):
    papers = []
    try:
        encoded = urllib.parse.quote(keyword)
        url = f"https://export.arxiv.org/api/query?search_query=all:{encoded}&start=0&max_results={count}&sortBy=relevance&sortOrder=descending"
        print(f"[抓取] 请求: {url}")
        response = requests.get(url, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
        if response.status_code != 200:
            print(f"[抓取] 状态码异常: {response.status_code}")
            return []

        root = ET.fromstring(response.content)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entries = root.findall('atom:entry', ns)
        print(f"[抓取] 原始返回 {len(entries)} 篇")

        for entry in entries:
            title = entry.find('atom:title', ns).text or "无标题"
            authors = [a.find('atom:name', ns).text for a in entry.findall('atom:author', ns) if
                       a.find('atom:name', ns) is not None]
            authors_str = ", ".join(authors)
            summary = entry.find('atom:summary', ns).text or ""
            link = entry.find("atom:link[@type='text/html']", ns)
            if link is None:
                link = entry.find('atom:link', ns)
            url_link = link.get('href') if link is not None else ''
            papers.append({
                "title": title.replace('\n', ' '),
                "authors": authors_str,
                "abstract": summary[:200] + "..." if summary else "",
                "url": url_link,
                "source": "arXiv"
            })
        print(f"[抓取] 成功抽取 {len(papers)} 篇")
    except Exception as e:
        print(f"[抓取] 失败: {e}")
    return papers
