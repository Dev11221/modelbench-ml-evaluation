import pytest
from fastapi.testclient import TestClient
from app.main import app
@pytest.fixture(scope='module')
def client():
    with TestClient(app) as test_client:
        yield test_client
def test_health(client):
    assert client.get('/api/health').json()['status']=='ok'
def test_upload_profile_training_history_report_and_delete(client):
    csv=b'feature,kind,target\n1,a,no\n2,b,yes\n3,a,no\n4,b,yes\n5,a,no\n6,b,yes\n7,a,no\n8,b,yes\n9,a,no\n10,b,yes\n11,a,no\n12,b,yes\n'
    r=client.post('/api/datasets/upload',files={'file':('test.csv',csv,'text/csv')}); assert r.status_code==200,r.text
    body=r.json(); assert body['rows']==12 and body['columns']==3 and len(body['preview']['rows'])==10
    assert client.get(f"/api/datasets/{body['id']}/preview").status_code==200
    e=client.post('/api/experiments',json={'dataset_id':body['id'],'name':'test','target_column':'target','algorithms':['Logistic Regression','Decision Tree'],'test_size':.25,'random_state':42}); assert e.status_code==200,e.text
    assert e.json()['status']=='COMPLETED'; assert len(e.json()['runs'])==2
    assert e.json()['runs'][0]['confusion_matrix'] and e.json()['runs'][0]['metrics']['accuracy']>=0
    assert client.get(f"/api/experiments/{e.json()['id']}/compare").status_code==200
    assert client.get(f"/api/experiments/{e.json()['id']}/report").status_code==200
    assert client.delete(f"/api/datasets/{body['id']}").status_code==204
def test_bad_upload_rejected(client):
    assert client.post('/api/datasets/upload',files={'file':('notes.txt',b'a,b\n1,2','text/plain')}).status_code==415
def test_unknown_dataset_returns_404(client):
    assert client.get('/api/datasets/999999').status_code==404
