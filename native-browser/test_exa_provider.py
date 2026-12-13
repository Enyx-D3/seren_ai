import asyncio
from exa_provider import request_body, normalize_exa, exa_search, OBJECTIVE

async def main():
    q='James Webb Space Telescope'; calls=[]; checks=[]
    def check(name, condition):
        assert condition, name
        checks.append(name);print('PASS',name)
    body=request_body(q)
    check('query preserved',body['query']==q)
    check('Lite only, no paid-mode escalation',body['type']=='lite')
    check('existing result cap',body['numResults']==8)
    check('recommended nested highlights only',body['contents']=={'highlights':True})
    check('pipeline objective',body['objective']==OBJECTIVE and bool(OBJECTIVE))
    check('minimal request fields',set(body)=={'query','objective','type','numResults','contents'})
    good={'title':' Example  title ','url':'https://example.org/a','highlights':[' First  excerpt. ','Second excerpt.']}
    data={'results':[good,good,{'title':'No evidence','url':'https://example.org/b'}, {'title':'Private','url':'https://127.0.0.1/','highlights':['x']},{'title':'Wrong type','url':'https://example.org/c','highlights':'x'}, {'title':'Unsafe','url':'javascript:alert(1)','highlights':['x']}]}
    expected=[{'title':'Example title','url':'https://example.org/a','excerpt':'First excerpt. Second excerpt.'}]
    check('real highlight mapping, dedupe, unsafe and unsupported rows removed',normalize_exa(data)==expected)
    check('eight result cap',len(normalize_exa({'results':[dict(good,url=f'https://example.org/{i}') for i in range(15)]}))==8)
    check('bounded excerpt',len(normalize_exa({'results':[dict(good,highlights=['a'*2000])]})[0]['excerpt'])==1100)
    check('empty results honest',normalize_exa({'results':[]})==[])
    try:normalize_exa({'error':'bad'})
    except ValueError:check('malformed result rejected',True)
    else:raise AssertionError('malformed accepted')
    async def transport(body,key):calls.append((body,key));return data
    check('transport contract',await exa_search(q,'fixture-key',transport=transport)==expected and calls==[(body,'fixture-key')])
    async def unavailable(body,key):raise ValueError('exa_http_429')
    try:await exa_search(q,'fixture-key',transport=unavailable)
    except ValueError as e:check('provider error propagates, no automatic retry',str(e)=='exa_http_429')
    else:raise AssertionError('fake success')
    print('EXA_COMPONENT_TOTAL',len(checks))
asyncio.run(main())
