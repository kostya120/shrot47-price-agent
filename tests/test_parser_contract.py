from src.collectors.parser_contract import eligible_parser_rows

ID = '11111111-1111-4111-8111-111111111111'
SNAP = '22222222-2222-4222-8222-222222222222'
URL = 'https://kolesa.kz/a/show/12345'

def sample():
    listing = {
        'source':'kolesa_kz', 'source_listing_id':'12345','url':URL,
        'title':'Генератор Audi A4 B5', 'description':'Телефон +7 777 123 45 67',
        'observed_price':35000, 'currency':'KZT','price_parse_status':'PARSED',
        'is_synthetic':False,'fetched_at':'2026-11-22T08:00:00+05:00','snapshot_id':SNAP,
        'observations':[{'url':URL}],
        'evidence':[{'field':'observed_price','location':'PRICE_BLOCK','quote':'35 000 ₸'}],
        'attributes_normalized':{'make':'Audi','model':'A4','generation':'B5','part_name':'Генератор'},
    }
    decision = {
        'schema_version':'1.0.0','job_id':ID,'source':'kolesa_kz',
        'source_listing_id':'12345','snapshot_id':SNAP,'included_in_calculation':True,
        'match_status':'VERIFIED_MATCH','reasons':[{'code':'MATCH_VERIFIED','explanation':'Exact'}],
    }
    return {'schema_version':'1.0.0','mode':'LIVE','job_id':ID,'status':'COMPLETED','listings':[listing]}, [decision]

def test_verified_row_imports_without_private_description():
    result,decisions=sample();rows=eligible_parser_rows(result,decisions)
    assert len(rows)==1 and rows[0]['price_kzt']==35000
    assert rows[0]['seller_phone'] is None and rows[0]['description']==''

def test_missing_price_evidence_excludes():
    result,decisions=sample();result['listings'][0]['evidence']=[]
    assert eligible_parser_rows(result,decisions)==[]

def test_disqualifying_reason_always_excludes():
    result,decisions=sample();decisions[0]['reasons'].append({'code':'PRICE_MISSING','explanation':'invalid'})
    assert eligible_parser_rows(result,decisions)==[]

def test_missing_decision_and_unverified_decision_exclude():
    result,decisions=sample()
    assert eligible_parser_rows(result,[])==[]
    decisions[0]['match_status']='LIKELY_MATCH'
    assert eligible_parser_rows(result,decisions)==[]

def test_fixture_and_foreign_or_spoofed_domain_exclude():
    result,decisions=sample();result['mode']='FIXTURE'
    assert eligible_parser_rows(result,decisions)==[]
    result['mode']='LIVE'
    result['listings'][0]['url']='https://kolesa.kz.evil.example/a/show/12345'
    assert eligible_parser_rows(result,decisions)==[]

def test_ambiguous_vehicle_excludes():
    result,decisions=sample();del result['listings'][0]['attributes_normalized']['generation']
    assert eligible_parser_rows(result,decisions)==[]

def test_non_numeric_or_boolean_price_excludes():
    for value in (None,False,0,'35000'):
        result,decisions=sample();result['listings'][0]['observed_price']=value
        assert eligible_parser_rows(result,decisions)==[]
