import json
from backend import store,worker
from backend.retention import prune_project,prune_all


def test_retention_preserves_source_active_and_latest_good_pdf(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path/'private')
    store.init()
    pid='a'*32;folder=store.DATA/pid;folder.mkdir()
    (folder/'source.pdf').write_bytes(b'original')
    (folder/'calibration-test.pdf').write_bytes(b'calibration')
    ids=['1'*32,'2'*32,'3'*32]
    with store.connect() as db:
        db.execute('INSERT INTO projects VALUES (?,?,?,?,?,?,?)',(pid,'Book','book.pdf','0','0','{}','{}'))
        for i,id in enumerate(ids):
            db.execute('INSERT INTO jobs (id,project_id,created,status,settings,plan) VALUES (?,?,?,?,?,?)',(id,pid,str(i),'running' if i==2 else 'complete','{}','{}'))
            for suffix in ('.pdf','.json'):(folder/(id+suffix)).write_bytes(b'output')
    prune_all()
    assert not (folder/(ids[0]+'.pdf')).exists()
    assert (folder/(ids[1]+'.pdf')).exists() and (folder/(ids[2]+'.pdf')).exists()
    # A failed attempt keeps the usable output and loses its unfinished artifacts.
    with store.connect() as db:db.execute("UPDATE jobs SET status='failed' WHERE id=?",(ids[2],))
    prune_project(pid)
    assert (folder/(ids[1]+'.pdf')).exists()
    assert not (folder/(ids[2]+'.pdf')).exists()
    # A successful replacement removes the previous PDF and manifest.
    (folder/(ids[2]+'.pdf')).write_bytes(b'new')
    (folder/(ids[2]+'.json')).write_bytes(b'new manifest')
    with store.connect() as db:db.execute("UPDATE jobs SET status='complete' WHERE id=?",(ids[2],))
    prune_project(pid)
    assert store.job(ids[1]) is None
    assert not (folder/(ids[1]+'.json')).exists()
    assert (folder/(ids[2]+'.pdf')).read_bytes()==b'new'
    assert (folder/'source.pdf').read_bytes()==b'original'
    assert (folder/'calibration-test.pdf').read_bytes()==b'calibration'
    prune_project(pid)
    assert store.job(ids[2])['status']=='complete'
