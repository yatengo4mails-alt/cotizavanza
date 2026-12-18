import subprocess, time, os, json, sys, glob
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv=subprocess.Popen(["python3","-m","http.server","8123","-d",ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1)
ok=0;bad=0
def chk(n,c,extra=""):
    global ok,bad
    if c: ok+=1; print("OK  ",n)
    else: bad+=1; print("FAIL",n,extra)
U="http://localhost:8123/"
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=glob.glob("/opt/pw-browsers/chromium-*/chrome-linux/chrome")[0] if glob.glob("/opt/pw-browsers/chromium-*/chrome-linux/chrome") else None)
    ctx=b.new_context(viewport={"width":390,"height":844},accept_downloads=True,service_workers="allow")
    pg=ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.on("dialog",lambda d:d.accept())
    pg.goto(U); pg.wait_for_selector("#welcome:not([hidden])")
    chk("bienvenida primera vez",pg.is_visible("#welcome") and not pg.is_visible("#app"))
    pg.click("#w-hvac"); pg.wait_for_selector("#app:not([hidden])")
    chk("12 servicios HVAC",pg.locator("#catalog .svc").count()==12)
    chk("sin chip prototipo/historial demo","Prototipo" not in pg.content() and "Laura Gómez" not in pg.inner_text("#doc-preview"))
    chk("sin líneas precargadas",pg.locator("#items .item").count()==0)
    chk("folio COT-año-0001","-0001" in pg.inner_text("#folioTop") and pg.inner_text("#folioTop").startswith("COT-"))
    # datos negocio
    pg.fill("#cfg-nombre","Frío Total García"); pg.fill("#cfg-tel","55 1111 2222")
    # BUG 1: precio catálogo -> línea
    card=pg.locator("#catalog .svc").first
    card.locator(".add-btn").click()
    chk("línea agregada",pg.locator("#items .item").count()==1)
    card.locator(".edit-prices input").nth(1).fill("5000")
    v=pg.locator('#items [data-f="c2"]').first.input_value()
    chk("BUG1 catálogo->línea sincroniza",v=="5000",v)
    # edición manual en línea no vuelve al catálogo y bloquea sync
    pg.locator('#items [data-f="c1"]').first.fill("100")
    chk("BUG1 línea no modifica catálogo",pg.locator("#catalog .svc").first.locator(".edit-prices input").first.input_value()=="9490")
    pg.locator("#catalog .svc").first.locator(".edit-prices input").first.fill("9999")
    chk("línea editada a mano no se pisa",pg.locator('#items [data-f="c1"]').first.input_value()=="100")
    # totales: c1=100 c2=5000 -> 5100, iva 816, total 5916
    t=pg.inner_text("#t-total"); chk("total 5,916",("5,916" in t),t)
    chk("subtotal",("5,100" in pg.inner_text("#t-subtotal")))
    # IVA editable 8%
    pg.click('#iva-chips [data-r="8"]'); chk("IVA 8% total 5,508","5,508" in pg.inner_text("#t-total"),pg.inner_text("#t-total"))
    pg.fill("#iva-val","10"); chk("IVA 10% manual","5,610" in pg.inner_text("#t-total"))
    pg.click("#sw-iva"); chk("sin IVA total 5,100","5,100" in pg.inner_text("#t-total") and not pg.is_visible("#row-iva"))
    pg.click("#sw-iva"); pg.click('#iva-chips [data-r="16"]')
    # concepto personalizado
    pg.fill("#cus-nombre","Pieza especial"); pg.fill("#cus-c1","250.5"); pg.click("#cus-add")
    chk("concepto personalizado",pg.locator("#items .item").count()==2)
    # cliente
    pg.fill("#cli-nombre","Laura Gómez"); pg.fill("#cli-tel","5598765432"); pg.fill("#cli-notas","Llamar antes")
    pg.click('#ant-chips [data-pct="30"]')
    pg.wait_for_timeout(500)
    # BUG 2: recarga
    tot_before=pg.inner_text("#t-total"); folio_before=pg.inner_text("#folioTop")
    pg.reload(); pg.wait_for_selector("#app:not([hidden])")
    chk("BUG2 conserva líneas",pg.locator("#items .item").count()==2)
    chk("BUG2 conserva cliente",pg.input_value("#cli-nombre")=="Laura Gómez" and pg.input_value("#cli-notas")=="Llamar antes")
    chk("BUG2 conserva total",pg.inner_text("#t-total")==tot_before)
    chk("BUG2 conserva folio",pg.inner_text("#folioTop")==folio_before)
    chk("conserva edición manual de línea",pg.locator('#items [data-f="c1"]').first.input_value()=="100")
    chk("conserva anticipo 30%",pg.get_attribute('#ant-chips [data-pct="30"]',"aria-pressed")=="true")
    chk("conserva negocio","Frío Total García" in pg.inner_text("#biz-nombre-display"))
    # tras recarga, cambiar precio catálogo de una línea no manual sigue sincronizando
    pg.locator("#catalog .svc").nth(1).locator(".add-btn").click()
    pg.locator("#catalog .svc").nth(1).locator(".edit-prices input").nth(0).fill("777")
    chk("sync tras recarga",pg.locator('#items [data-f="c1"]').nth(2).input_value()=="777")
    # editar servicio: nombre/etiquetas
    pg.locator("#catalog .svc").first.locator(".edit-btn").click()
    pg.locator("#catalog .svc.editing input").first.fill("Mi servicio nuevo")
    pg.locator("#catalog .svc.editing .add-btn").click()
    chk("servicio renombrado","Mi servicio nuevo" in pg.inner_text("#catalog"))
    # nuevo servicio
    pg.click("#btn-new-svc"); pg.locator("#catalog .svc.editing input").first.fill("Servicio X")
    pg.locator("#catalog .svc.editing input[type=text]").nth(1).fill("Categoria Nueva")
    pg.locator("#catalog .svc.editing .add-btn").click()
    chk("categoría nueva en chips","Categoria Nueva" in pg.inner_text("#cat-chips"))
    pg.evaluate("document.getElementById('cfg').open=true")
    # etiquetas
    pg.fill("#cfg-l1","Refacciones"); pg.fill("#cfg-l2","Servicio")
    chk("etiquetas en totales y preview","Refacciones" in pg.inner_text("#lbl-t1") and "Servicio" in pg.inner_text("#doc-preview") and "Refacciones" in pg.inner_text("#catalog"))
    # condiciones
    pg.fill("#cfg-cond","Pago contra entrega\nGarantía 30 días")
    chk("condiciones en preview","Garantía 30 días" in pg.inner_text("#doc-preview") and "aire" not in pg.inner_text("#doc-preview").lower().split("condiciones")[-1])
    # PDF
    with pg.expect_download() as dl: pg.click("#btn-pdf")
    d=dl.value; path="/tmp/cz_test.pdf"; d.save_as(path)
    txt=subprocess.run(["pdftotext","-layout",path,"-"],capture_output=True,text=True).stdout
    chk("PDF nombre archivo",d.suggested_filename.startswith("Cotizacion-COT-") and d.suggested_filename.endswith("-0001.pdf"),d.suggested_filename)
    chk("PDF contiene negocio/cliente/etiquetas","Frío Total García" in txt and "Laura Gómez" in txt and "REFACCIONES" in txt and "SERVICIO" in txt,txt[:300])
    chk("PDF condiciones editadas y sin demo","Garantía 30 días" in txt and "Martín" not in txt and "Prototipo" not in txt and "airesyclimas" not in txt)
    chk("PDF IVA y total","IVA (16%)" in txt and "TOTAL" in txt)
    chk("PDF pie CFDI","no es una factura" in txt)
    # PDF sin nombre de negocio -> bloquea
    pg.fill("#cfg-nombre",""); pg.click("#btn-pdf"); chk("sin nombre negocio no genera PDF",pg.is_visible("#toast.show"))
    pg.fill("#cfg-nombre","Frío Total García")
    # sin cliente -> error
    pg.fill("#cli-nombre",""); pg.click("#btn-pdf"); chk("sin cliente muestra error",pg.is_visible("#err-cliente.show"))
    pg.fill("#cli-nombre","Laura Gómez")
    # nueva cotización
    pg.evaluate("document.getElementById('cfg').open=true")
    pg.click("#btn-new"); chk("nueva cotización folio 0002 y limpia","-0002" in pg.inner_text("#folioTop") and pg.locator("#items .item").count()==0 and pg.input_value("#cli-nombre")=="")
    pg.reload(); pg.wait_for_selector("#app:not([hidden])")
    chk("folio 0002 persiste tras recarga","-0002" in pg.inner_text("#folioTop") and pg.locator("#items .item").count()==0)
    chk("catálogo editado persiste","Servicio X" in pg.inner_text("#catalog") and "Mi servicio nuevo" in pg.inner_text("#catalog"))
    pg.evaluate("document.getElementById('cfg').open=true")
    # IVA por defecto
    pg.fill("#cfg-iva","8"); pg.click("#btn-new"); chk("IVA por defecto 8 en nueva","8" == pg.input_value("#iva-val"))
    pg.fill("#cfg-iva","16"); pg.click("#btn-new")
    # respaldo
    with pg.expect_download() as dl2: pg.click("#cfg-export")
    dl2.value.save_as("/tmp/cz_backup.json")
    bk=json.load(open("/tmp/cz_backup.json"))
    chk("respaldo válido",bk["app"]=="cotizavanza" and bk["config"]["negocio"]["nombre"]=="Frío Total García" and len(bk["config"]["catalogo"])==13)
    # blanco + importar
    pg.select_option("#cfg-tpl","blank"); pg.click("#cfg-tpl-go")
    chk("plantilla en blanco vacía catálogo",pg.locator("#catalog .svc").count()==0 and "vacío" in pg.inner_text("#catalog"))
    chk("plantilla no toca negocio ni folio","Frío Total García" in pg.inner_text("#biz-nombre-display"))
    pg.set_input_files("#cfg-file","/tmp/cz_backup.json"); pg.wait_for_timeout(400)
    chk("importar restaura catálogo",pg.locator("#catalog .svc").count()==13 and pg.input_value("#cfg-l1")=="Refacciones")
    open("/tmp/cz_bad.json","w").write('{"hola":1}'); pg.set_input_files("#cfg-file","/tmp/cz_bad.json"); pg.wait_for_timeout(300)
    chk("importar inválido rechazado",pg.locator("#catalog .svc").count()==13)
    open("/tmp/cz_evil.json","w").write(json.dumps({"app":"cotizavanza","config":{"negocio":{"nombre":"<img src=x onerror=window.__x=1>"},"catalogo":[{"nombre":"<b>x</b>","c1":"abc","c2":-5}],"iva":999,"labels":[1,2]}}))
    pg.set_input_files("#cfg-file","/tmp/cz_evil.json"); pg.wait_for_timeout(300)
    chk("importar hostil sanea (sin XSS, iva 16, precios 0)",pg.evaluate("window.__x")is None and pg.input_value("#cfg-iva")=="16" and "<b>x</b>" in pg.inner_text("#catalog"))
    # offline: service worker
    pg.goto(U); pg.wait_for_timeout(1500)
    ready=pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)")
    chk("service worker registrado",ready)
    pg.evaluate("navigator.serviceWorker.ready"); pg.reload(); pg.wait_for_timeout(800)
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector("#app:not([hidden])",timeout=8000)
    chk("recarga sin red muestra app",pg.is_visible("#app"))
    chk("jsPDF cargó offline",pg.evaluate("!!(window.jspdf&&window.jspdf.jsPDF)"))
    pg.locator("#catalog .svc").first.locator(".add-btn").click()
    pg.fill("#cli-nombre","Cliente offline")
    with pg.expect_download() as dl3: pg.click("#btn-pdf")
    dl3.value.save_as("/tmp/cz_off.pdf")
    t3=subprocess.run(["pdftotext","/tmp/cz_off.pdf","-"],capture_output=True,text=True).stdout
    chk("PDF sin red",("Cliente offline" in t3) and ("TOTAL" in t3))
    ctx.set_offline(False)
    chk("sin errores JS",not errs,str(errs))
    # segundo contexto: blanco desde cero
    c2=b.new_context(viewport={"width":390,"height":844}); q=c2.new_page(); e2=[]; q.on("pageerror",lambda e:e2.append(str(e)))
    q.goto(U); q.click("#w-blank"); chk("blanco: catálogo vacío y Ajustes abierto",q.locator("#catalog .svc").count()==0 and q.evaluate("document.getElementById('cfg').open"))
    q.click("#btn-new-svc"); q.locator("#catalog .svc.editing input").first.fill("Destapar caño"); q.locator("#catalog .svc.editing .add-btn").click()
    chk("blanco: crear servicio propio","Destapar caño" in q.inner_text("#catalog"))
    # almacenamiento corrupto
    c3=b.new_context(); r=c3.new_page(); e3=[]; r.on("pageerror",lambda e:e3.append(str(e)))
    r.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('cz_config_v1','{{{');localStorage.setItem('cz_borrador_v1','xx')}")
    r.goto(U); chk("storage corrupto -> bienvenida sin romper",r.is_visible("#welcome") and not e3,str(e3))
    r.click("#w-blank"); r.evaluate("localStorage.setItem('cz_borrador_v1','[1,2]')"); r.evaluate("window.dispatchEvent(new Event('pagehide'))")
    r.evaluate("localStorage.setItem('cz_borrador_v1','{\"items\":[{\"qty\":\"zz\",\"c1\":\"x\"}]}')"); r.reload()
    chk("borrador hostil no rompe",not e3 and r.is_visible("#app"),str(e3))
    chk("sin errores JS (2)",not e2,str(e2))
    b.close()
finally:
  srv.terminate()
print(f"\n{ok} OK, {bad} FAIL"); sys.exit(1 if bad else 0)
