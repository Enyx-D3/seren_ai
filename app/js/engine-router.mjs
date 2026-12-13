// Three independent operations; URL-looking invalid inputs never become queries.
export function routeInput(raw, address) {
  const value=String(raw??'').trim();
  const url=address(value);
  if(url)return {engine:'browse',url};
  if(!value||value.length>400||/[\x00-\x1f\x7f]/.test(value)||/^[a-z][a-z\d+.-]*:/i.test(value)||(!/\s/.test(value)&&/[./\\@]/.test(value)))return {engine:'invalid'};
  return {engine:'search',query:value};
}
export function fetchReceipt(data,requested,address) {
  if(data?.engine!=='fetch'||data.state!=='fetched'||data.requestedUrl!==requested||typeof data.url!=='string'||address(data.url)!==data.url||data.httpStatus!==200||typeof data.title!=='string'||data.title.length>500||typeof data.text!=='string'||!data.text.trim()||data.text.length>100000||!Array.isArray(data.links)||data.links.length>60)throw Error('Invalid fetch receipt.');
  const links=data.links.filter(item=>typeof item?.title==='string'&&item.title.length<=200&&typeof item.url==='string'&&address(item.url)===item.url).map(item=>({title:item.title,url:item.url}));
  return {engine:'fetch',state:'fetched',requestedUrl:requested,url:data.url,title:data.title,text:data.text,links,httpStatus:200,elapsedMs:Number.isFinite(data.elapsedMs)?data.elapsedMs:null,scope:'Public HTML text extraction, not a rendered page or independently verified facts.'};
}
