from core.database import Database


def test_save_paper_success(tmp_path):
    db = Database(str(tmp_path / "test.db"))

    result = db.save_paper(
        title="test title",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )

    assert result is True

    rows = db.get_today_pushed_by_direction("computer vision")
    assert len(rows) == 1
    assert rows[0][1] == "test title"

    db.conn.close()


def test_save_paper_duplicate_title(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    result = db.save_paper(
        title="test title",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    result2 = db.save_paper(
        title="test title",
        authors="test authors1",
        abstract="test abstract1",
        url="https://arxiv.org/abs/2401.1234",
        source="arxiv",
        direction="RGB-T"
    )

    assert result is True
    assert result2 is False

    db.conn.close()

def test_toggle_favorite(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    result = db.save_paper(
        title="test title",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    db.toggle_favorite("test title")
    rows = db.get_today_pushed_by_direction("computer vision")
    assert rows[0][8] == 1
    db.toggle_favorite("test title")
    rows = db.get_today_pushed_by_direction("computer vision")
    assert rows[0][8] == 0
    db.conn.close()

def test_delete_paper(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    result = db.save_paper(
        title="test title",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    deleted = db.delete_paper_by_title("test title")
    assert deleted is True
    rows = db.get_today_pushed_by_direction("computer vision")
    assert len(rows) == 0
    redeleted = db.delete_paper_by_title("test title")
    assert redeleted is False

def test_get_favorite(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    result1 = db.save_paper(
        title="A",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    result2 = db.save_paper(
        title="B",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    db.toggle_favorite("A")
    rows = db.get_favorites_by_direction("computer vision")
    assert rows[0][1] == "A"

def test_get_favorites_keeps_deleted(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    result1 = db.save_paper(
        title="A",
        authors="test authors",
        abstract="test abstract",
        url="https://arxiv.org/abs/2401.12345",
        source="arxiv",
        direction="computer vision"
    )
    db.toggle_favorite("A")
    rows = db.get_favorites_by_direction("computer vision")
    db.delete_paper_by_title("A")
    rows = db.get_favorites_by_direction("computer vision")
    assert rows[0][1] == "A"