# Pharmacy on the Park website build.
# Usage: python build.py   -> writes the finished website to _site/ (and a one-file preview to _preview/)
# Requires: pip install pillow playwright && playwright install chromium
import re, json, os, base64, glob, shutil
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)))
s=open('src/site.tpl.html').read()
# ---- health articles added by the Article Planner: one JSON file per article in src/articles/ (see CLAUDE.md) ----
ARTICLES=[json.load(open(f)) for f in sorted(glob.glob('src/articles/*.json'))]
for a in ARTICLES:
  k=a['key']; assert re.fullmatch(r'learn-[a-z]+(-[a-z]+)*',k), 'article key must be learn- plus lowercase words: '+k
  block='<!-- ================= '+k.upper().replace('-',' ')+' ================= -->\n<div class="page" id="p-'+k+'">\n'+a['html'].strip()+'\n</div>\n\n'
  card=('<a class="card" href="#'+k+'" style="text-decoration:none;color:inherit"><span class="ic'+(' g' if a.get('iconGreen') else '')+'"><svg><use href="#i-'+a.get('icon','check')+'"/></svg></span>'
        '<span class="eyebrow">'+a['eyebrow']+'</span><h3>'+a['cardTitle']+'</h3><p>'+a['cardText']+'</p><span class="textlink">Read the guide <svg><use href="#i-arrow"/></svg></span></a>\n        ')
  for old,new in [('<!-- ================= PRIVACY ================= -->',block+'<!-- ================= PRIVACY ================= -->'),
                  (",send:'contact'",",'"+k+"':'"+k+"',send:'contact'"),
                  ("'learn-switch':'about'","'learn-switch':'about','"+k+"':'about'"),
                  ('<!-- ARTICLE CARDS -->',card+'<!-- ARTICLE CARDS -->')]:
    assert s.count(old)==1, old; s=s.replace(old,new,1)
for k,f in [('CSS_BASE','css_base.txt'),('ICONS','icons.txt'),('MAP','map.txt'),('LIB','library.json')]:
  s=s.replace('{{'+k+'}}',open('src/'+f).read())
LOGO_B64=base64.b64encode(open('src/logo.svg','rb').read()).decode()
s=s.replace('{{LOGO}}',LOGO_B64)
LOGO_DARK_B64=base64.b64encode(open('src/logo-dark.svg','rb').read()).decode()   # white-lettering version for the dark footer
s=s.replace('{{LOGODARK}}',LOGO_DARK_B64)
LIBJSON=open('src/library.json').read()
FORMS=sorted(f[:-4] for f in os.listdir('src/forms') if f.endswith('.svg'))
FDATA={k:'data:image/svg+xml;base64,'+base64.b64encode(open('src/forms/'+k+'.svg','rb').read()).decode() for k in FORMS}
ART=s.replace('{{MEDPAGES}}','false').replace('{{FORMIMG}}',json.dumps(FDATA))
ART=re.sub(r'\{\{FORM:([a-z-]+)\}\}',lambda m:FDATA[m.group(1)],ART)
s=s.replace('{{MEDPAGES}}','true').replace('{{FORMIMG}}',json.dumps({k:'/forms/'+k+'.svg' for k in FORMS}))
s=re.sub(r'\{\{FORM:([a-z-]+)\}\}',lambda m:'/forms/'+m.group(1)+'.svg',s)
assert not [x for x in re.findall(r'\{\{([A-Z_]+)', s) if x not in ('LG','FORM')], re.findall(r'\{\{([A-Z_]+)', s)
LOGOF={f.rsplit('.',1)[0]:f for f in os.listdir('src/logos')}
MIME={'svg':'image/svg+xml','png':'image/png','jpg':'image/jpeg'}
def lg_data(m):
  f=LOGOF[m.group(1)]; return 'data:'+MIME[f.rsplit('.',1)[1]]+';base64,'+base64.b64encode(open('src/logos/'+f,'rb').read()).decode()
os.makedirs('_preview',exist_ok=True); open('_preview/pharmacy-on-the-park.html','w').write(re.sub(r'\{\{LG:([a-z0-9-]+)\}\}',lg_data,ART))   # artifact version
s=re.sub(r'\{\{LG:([a-z0-9-]+)\}\}',lambda m:'/logos/'+LOGOF[m.group(1)],s)
DOMAIN='https://pharmacyonthepark.com'
GA_ID='G-HS4GHY046F'   # Google Analytics 4 measurement ID (G-XXXXXXXXXX); leave empty to publish without tracking
GA=(f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{GA_ID}",{{allow_google_signals:false,allow_ad_personalization_signals:false}});</script>\n' if GA_ID else '')
shutil.rmtree('_site',ignore_errors=True); os.makedirs('_site')
shutil.copy('src/logo.svg','_site/logo.svg'); shutil.copy('src/logo-dark.svg','_site/logo-dark.svg')
s=s.replace('data:image/svg+xml;base64,'+LOGO_B64,'/logo.svg').replace('data:image/svg+xml;base64,'+LOGO_DARK_B64,'/logo-dark.svg')
lg=Image.open('src/logo.png').convert('RGB'); og=Image.new('RGB',(1200,630),'white')
lg.thumbnail((980,420)); og.paste(lg,((1200-lg.width)//2,(630-lg.height)//2)); og.save('_site/og-image.png',optimize=True)
open('_site/favicon.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="4" y="18" width="30" height="28" rx="14" fill="#5FBA51"/><rect x="18" y="18" width="16" height="28" fill="#5FBA51"/><rect x="30" y="18" width="30" height="28" rx="14" fill="#005687"/><rect x="30" y="18" width="16" height="28" fill="#005687"/></svg>')
start=s.index('<!-- ================= HOME ================= -->'); end=s.index('<section class="cta-band">')
prefix=s[:start]; suffix=s[end:]; body=s[start:end]
pages={}
for b in re.split(r'(?=<!-- ================= [A-Z ]+ ================= -->)',body):
  m=re.search(r'<div class="page" id="p-([a-z-]+)">',b)
  if m: pages[m.group(1)]=b.replace(m.group(0),'<div class="page on" id="p-'+m.group(1)+'">')
URL={'home':'/','retail':'/retail-pharmacy/','supplements':'/retail-pharmacy/supplements/','discount':'/retail-pharmacy/discount-program/','insurance':'/retail-pharmacy/insurance/','service':'/retail-pharmacy/fast-service/','otc':'/retail-pharmacy/otc-products/','compounding':'/compounding/','hormone-therapy':'/compounding/hormone-therapy/','mcas':'/compounding/mast-cell-activation-syndrome/','vegan-capsules':'/compounding/vegan-dye-free-capsules/','peptides':'/compounding/bpc-157-nad-glutathione/','hair-loss':'/compounding/hair-loss/','veterinary':'/veterinary/','fip':'/veterinary/fip-medication/','vet-lunch':'/veterinary/lunch-and-learn/','vet-clinics':'/veterinary/for-veterinarians/','vet-cushings':'/veterinary/cushings-disease-in-dogs/','vet-seizures':'/veterinary/seizure-medication-dogs-cats/','vet-heart':'/veterinary/heart-medication-dogs-cats/','vet-kidney':'/veterinary/kidney-disease-in-cats/','vet-exotics':'/veterinary/exotic-zoo-wildlife/','vet-horses':'/veterinary/horses/','prescribers':'/prescribers/','about':'/about/','quality':'/about/quality/','choose':'/how-to-choose-a-compounding-pharmacy/','contact':'/contact/','privacy':'/privacy-policy/','hipaa':'/notice-of-privacy-practices/','terms':'/terms-of-use/','shipping':'/shipping-policy/','returns':'/returns-and-refunds/','accessibility':'/accessibility/','notfound':'/404/','medications':'/medications/','ldn':'/low-dose-naltrexone/','areas':'/areas/','area-orlando':'/areas/orlando-winter-park/','area-east-orlando':'/areas/east-orlando-ucf/','area-seminole':'/areas/seminole-county/','area-florida':'/areas/florida-shipping/','learn':'/learn/','learn-ldn':'/learn/starting-low-dose-naltrexone/','learn-pets':'/learn/how-to-give-pets-medicine/','learn-hormones':'/learn/compounded-hormone-therapy-basics/','learn-switch':'/learn/how-to-switch-pharmacies/'}
EXTRA={'send':'/contact/#send-sec','about-quality':'/about/#about-quality-sec'}
TOP={'vet-clinics':'veterinary','vet-cushings':'veterinary','vet-seizures':'veterinary','vet-heart':'veterinary','vet-kidney':'veterinary','vet-exotics':'veterinary','vet-horses':'veterinary','ldn':'compounding','supplements':'retail','discount':'retail','insurance':'retail','service':'retail','otc':'retail','mcas':'compounding','vegan-capsules':'compounding','peptides':'compounding','hair-loss':'compounding','vet-lunch':'veterinary','hormone-therapy':'compounding','fip':'veterinary','quality':'about','choose':'about','area-orlando':'areas','area-east-orlando':'areas','area-seminole':'areas','area-florida':'areas','learn-ldn':'learn','learn-pets':'learn','learn-hormones':'learn','learn-switch':'learn'}
META={
"areas":("Areas We Serve | Pharmacy on the Park, Oviedo FL","Compounding and retail pharmacy in Oviedo serving Orlando, Winter Park, East Orlando, UCF and Seminole County, with shipping across Florida, Maine and Colorado."),
"area-orlando":("Compounding Pharmacy for Orlando & Winter Park, FL","Compounded medications, hormone therapy, LDN ($60 for 90) and pet meds for Orlando and Winter Park. Ready same day to 24 hours; pick up in Oviedo or ship in Florida."),
"area-east-orlando":("Pharmacy Near UCF & East Orlando | Pharmacy on the Park","Independent pharmacy and compounding lab just north of UCF: transfers, $9 for 90-day meds, same-day fills, LDN and pet compounding for East Orlando and Alafaya."),
"area-seminole":("Compounding & Pet Pharmacy in Seminole County, FL","Pet and human compounding for Winter Springs, Casselberry, Longwood, Lake Mary, Sanford and Chuluota: flavored pet meds, FIP medication, hormones and LDN."),
"area-florida":("Compounding Pharmacy That Ships in Florida | LDN & Pet Meds","Compounded LDN, hormone therapy and pet medications shipped to your Florida address, plus Maine and Colorado. Accredited Oviedo pharmacy. Call 407-977-9779."),
"learn":("Health Articles from Our Pharmacists | Pharmacy on the Park","Practical guides on low-dose naltrexone, giving pets medicine, compounded hormone therapy and switching pharmacies, reviewed by our pharmacist."),
"learn-ldn":("Starting Low-Dose Naltrexone (LDN): What to Expect","How prescribers usually start LDN, side effects in the first weeks, opioid cautions, questions to ask, and compounded LDN tablets for $60 for 90."),
"learn-pets":("How to Give a Cat or Dog Liquid Medicine: Pharmacist Tips","Step-by-step oral syringe technique, pill tips, transdermal ear gels and flavors that help when your pet refuses medicine, from a veterinary compounding pharmacy."),
"learn-hormones":("Compounded Bioidentical Hormone Therapy: The Basics","What bioidentical hormones are, when compounding makes sense, creams vs. capsules vs. troches, and how to use hormone creams safely at home."),
"learn-switch":("How to Switch Pharmacies in One Phone Call | Oviedo, FL","What to have ready, what your new pharmacy handles for you, and how to save with $9 for a 90-day supply. Transfer to Pharmacy on the Park in Oviedo."),
'ldn':("LDN Compounding Pharmacy | Low-Dose Naltrexone $60 for 90","Accredited low-dose naltrexone (LDN) compounding pharmacy in Oviedo near Orlando. 1, 1.5, 3 and 4.5 mg tablets $60 for 90. Ships FL, ME and CO."),
'medications':("Compounded Medication Library | Pharmacy on the Park","Search 230+ medications we compound for people and pets in Oviedo, FL: dosage forms, flavors, common uses, side effects and research links."),
'home':("Pharmacy on the Park | Compounding Pharmacy in Oviedo, FL","Family-owned compounding pharmacy in Oviedo, FL. Compounded LDN 1, 1.5, 3 and 4.5 mg tablets $60 for 90. Hormone therapy, pet medications and FIP treatment. Accredited. Call 407-977-9779."),
'retail':("Retail Pharmacy in Oviedo, FL | Transfers & Refills","Switch to Pharmacy on the Park in Oviedo, FL. We handle prescription transfers and refills, accept most insurance plans, and a real person answers the phone."),
'supplements':("Professional Supplements in Oviedo, FL | Pharmacy on the Park","Shop Pure Encapsulations, Ortho Molecular Products, Genestra, MaryRuth's and more in Oviedo, FL. We special order supplements and keep them stocked for you."),
'discount':("$9 for 90 Days: Low-Cost Medications in Oviedo, FL","Hundreds of medications for $9 for a 90-day supply at Pharmacy on the Park in Oviedo, FL. No insurance, no discount card and no sign-up. Competitive cash prices and price matching."),
'insurance':("Insurance Accepted | Pharmacy on the Park, Oviedo FL","Pharmacy on the Park in Oviedo, FL accepts most prescription insurance plans. Call 407-977-9779 to check your plan, transfer your prescriptions or ask about cash prices."),
'service':("Fast, Reliable Pharmacy Service in Oviedo, FL","Same-day prescription fills, short wait times and a text when your prescription is ready. Refill by phone, text, online or with our MobileScripts app."),
'otc':("Over-the-Counter Products in Oviedo, FL | Pharmacy on the Park","Cold and flu, pain relief, allergy, first aid and baby care products in Oviedo, FL, with a pharmacist to help you choose. 784 S. Central Ave. 407-977-9779."),
'hair-loss':("Hair Loss Treatment and Low-Dose Oral Minoxidil | Oviedo, FL","Types of hair loss and how they're treated: low-dose oral minoxidil, finasteride, spironolactone and compounded scalp solutions, with links to the research."),
'peptides':("BPC-157, NAD+ and Glutathione (Coming Soon) | Oviedo, FL","Coming soon: compounded BPC-157, NAD+ and glutathione injections by prescription only. Not FDA-approved. Florida 503A pharmacy in Oviedo. 407-977-9779."),
'vegan-capsules':("Vegan Pharmacy: Vegan, Dye-Free Compounded Capsules | Oviedo, FL","Vegan compounding pharmacy in Oviedo, FL. Medications prepared in plant-based, gelatin-free, dye-free capsules for dietary restrictions. 407-977-9779."),
'mcas':("Compounding for MCAS (Mast Cell Activation Syndrome) | Oviedo, FL","Dye-free and allergen-free compounded medications for mast cell activation syndrome: ketotifen, antihistamines, famotidine, montelukast and LDN, in custom strengths. Oviedo, FL. 407-977-9779."),
'vet-clinics':('Veterinary Compounding for Clinics | Oviedo, FL','Veterinary compounding for clinics and specialists: custom strengths, flavors and forms, pharmacist formulation help, same-day to 24-hour turnaround. Fax 407-977-0079.'),
'vet-cushings':("Compounded Trilostane for Dogs with Cushing's | Oviedo, FL","Cushing's disease in dogs: how trilostane is used, why small dogs often need a compounded strength or flavored liquid, and what to watch for. Pharmacy on the Park, Oviedo."),
'vet-seizures':('Seizure Medication for Dogs and Cats | Compounding, Oviedo FL','Phenobarbital, potassium bromide, levetiracetam and zonisamide for dogs and cats in flavored liquids, treats and capsules. Tips for steady dosing. Pharmacy on the Park.'),
'vet-heart':('Heart Medication for Dogs and Cats | Compounded Pimobendan','Compounded heart medications for dogs and cats, including pimobendan, furosemide, benazepril, atenolol and clopidogrel, in flavors and doses pets take. Oviedo, FL.'),
'vet-kidney':('Kidney Disease Medication for Cats | Compounding, Oviedo FL','Chronic kidney disease in cats: amlodipine, phosphate binders, potassium, calcitriol and appetite medications compounded in tiny doses and flavors cats accept.'),
'vet-exotics':('Compounding for Exotic Pets, Zoo Animals and Wildlife | Florida','Compounded medications for rabbits, birds, reptiles, ferrets and small mammals, plus zoo, sanctuary and wildlife rehabilitation patients. Pharmacy on the Park, Oviedo, FL.'),
'vet-horses':('Compounded Medication for Horses | Equine Pastes and Powders','Compounded equine medications from your veterinarian: flavored pastes, powders and suspensions for horses, ponies and miniature horses. Pharmacy on the Park, Oviedo, FL.'),
'vet-lunch':("Lunch and Learn for Veterinary Teams | Pharmacy on the Park","Veterinary practices: book a lunch and learn and we'll come to your clinic to share compounded pet medications, flavors, pricing and same-day to 24-hour turnaround. Oviedo, FL."),
'compounding':("Compounding Pharmacy in Oviedo, FL | Pharmacy on the Park","Custom compounded medications in Oviedo, FL: capsules, creams, troches, rapid-dissolve tablets and more. Accredited, USP <800> compliant, nonsterile and select sterile."),
'hormone-therapy':("Compounded Hormone Therapy in Oviedo, FL","Compounded bioidentical hormone therapy in Oviedo, FL: estradiol, estriol, Biest, progesterone, testosterone and DHEA, prepared as your clinician prescribes."),
'veterinary':("Veterinary Compounding Pharmacy in Oviedo, FL","Compounded pet medications for dogs, cats and exotics: flavored liquids, treats, transdermals and more. Pickup in Oviedo or shipping to Florida, Maine and Colorado."),
'fip':("GS-441524 for Cats with FIP | Florida Pharmacy","Pharmacy on the Park fills veterinary prescriptions for GS-441524 to treat FIP in cats. Pickup in Oviedo or shipping to Florida, Maine and Colorado. Call 407-977-9779."),
'prescribers':("For Prescribers | Compounding Partner in Central Florida","Human and veterinary prescribers: talk formulations with a pharmacist. Fax 407-977-0079, phone 407-977-9779. Accredited, USP <800> compliant compounding pharmacy."),
'about':("About Pharmacy on the Park | Family-Owned in Oviedo, FL","Family-owned pharmacy in Oviedo, FL, opened in 2022 and led by Ian Tasman, PharmD. Accredited and USP <800> compliant, and active with Orlando Science Center, Girl Scouts and local teams."),
'quality':("Quality & Sourcing | USP <795>, <797> & <800> | Pharmacy on the Park","Pharmacy on the Park exceeds Florida compounding standards: USP <800> compliant, meets USP <795> and <797>, every sterile batch tested by Pharmetric Labs and a certified clean room."),
'choose':("How to Choose a Compounding Pharmacy | Pharmacy on the Park","What to look for in a compounding pharmacy: accreditation, USP <795>, <797> and <800>, lab standards, ingredient sourcing, independent testing and written procedures, plus questions to ask."),
'privacy':("Privacy Policy | Pharmacy on the Park, Oviedo FL","How Pharmacy on the Park handles information on pharmacyonthepark.com: contact form messages, Google Analytics, and how your prescription information is protected under HIPAA."),
'hipaa':("Notice of Privacy Practices (HIPAA) | Pharmacy on the Park","How Pharmacy on the Park may use and share your health information, your rights under HIPAA, and how to contact our Privacy Officer or file a complaint."),
'terms':("Terms of Use | Pharmacy on the Park, Oviedo FL","Terms for using pharmacyonthepark.com: general information, not medical advice; emergencies; prescriptions; and links to other websites."),
'shipping':("Shipping Policy | Florida, Maine & Colorado | Pharmacy on the Park","Pick up in Oviedo, FL or we ship prescriptions and compounded medications to Florida, Maine and Colorado. Costs, timing, cold packing and lost or damaged packages."),
'returns':("Returns & Refunds | Pharmacy on the Park, Oviedo FL","Why prescription medications can't be returned once dispensed, what we do if we make a mistake, and returns for over-the-counter products and supplements."),
'accessibility':("Accessibility Statement | Pharmacy on the Park","Pharmacy on the Park works to make its website accessible to everyone (WCAG 2.1 AA). Call 407-977-9779 if anything is hard to use."),
'notfound':("Page Not Found | Pharmacy on the Park","The page you were looking for couldn't be found. Visit our home page or call 407-977-9779."),
'contact':("Contact & Directions | Pharmacy on the Park, Oviedo FL","784 S. Central Ave, Oviedo, FL 32765. Phone 407-977-9779, fax 407-977-0079. Hours, directions, reviews and how to send a prescription."),
}
NAMES={'vet-clinics':'For Veterinary Clinics','vet-cushings':"Cushing's Disease in Dogs",'vet-seizures':'Seizure Medication for Dogs and Cats','vet-heart':'Heart Medication for Dogs and Cats','vet-kidney':'Kidney Disease in Cats','vet-exotics':'Exotics, Zoo and Wildlife','vet-horses':'Horses',"areas":"Areas We Serve","area-orlando":"Orlando and Winter Park","area-east-orlando":"East Orlando and UCF","area-seminole":"Seminole County","area-florida":"Shipping in Florida","learn":"Health Articles","learn-ldn":"Starting LDN","learn-pets":"Giving Pets Medicine","learn-hormones":"Hormone Therapy Basics","learn-switch":"Switching Pharmacies",'ldn':'Low-Dose Naltrexone (LDN)','medications':'Medication Library','supplements':'Supplements','discount':'$9 for 90 Days','insurance':'Insurance','service':'Fast, Reliable Service','otc':'Over-the-Counter Products','mcas':'Mast Cell Activation Syndrome (MCAS)','vegan-capsules':'Vegan and Dye-Free Capsules','peptides':'BPC-157, NAD+ and Glutathione','hair-loss':'Hair Loss Treatment','vet-lunch':'Lunch and Learn for Veterinary Teams','retail':'Retail Pharmacy','compounding':'Human Compounding','hormone-therapy':'Hormone Therapy','veterinary':'Veterinary Pharmacy','fip':'FIP Medication','prescribers':'For Prescribers','about':'About Us','quality':'Quality and Sourcing','choose':'How to Choose a Compounding Pharmacy','contact':'Contact','privacy':'Privacy Policy','hipaa':'Notice of Privacy Practices','terms':'Terms of Use','shipping':'Shipping Policy','returns':'Returns and Refunds','accessibility':'Accessibility','notfound':'Page Not Found'}
for a in ARTICLES:
  URL[a['key']]='/learn/'+a['slug']+'/'; META[a['key']]=(a['metaTitle'],a['metaDesc']); NAMES[a['key']]=a['name']; TOP[a['key']]='learn'
PUBDATE={a['key']:a['published'] for a in ARTICLES}
PUBDATE['hair-loss']='2026-12-04'
business={"@context":"https://schema.org","@type":"Pharmacy","@id":DOMAIN+"/#pharmacy","name":"Pharmacy on the Park","url":DOMAIN+"/","logo":DOMAIN+"/logo.svg","image":DOMAIN+"/og-image.png",
 "description":"Family-owned retail and compounding pharmacy in Oviedo, Florida serving patients, pet owners and prescriber offices.",
 "telephone":"+1-407-977-9779","faxNumber":"+1-407-977-0079","email":"info@pharmacyonthepark.com",
 "address":{"@type":"PostalAddress","streetAddress":"784 S Central Ave","addressLocality":"Oviedo","addressRegion":"FL","postalCode":"32765","addressCountry":"US"},
 "openingHoursSpecification":[{"@type":"OpeningHoursSpecification","dayOfWeek":["Monday","Tuesday","Wednesday","Thursday","Friday"],"opens":"09:00","closes":"18:00"},{"@type":"OpeningHoursSpecification","dayOfWeek":"Saturday","opens":"09:00","closes":"12:00"}],
 "areaServed":[{"@type":"City","name":"Oviedo"},{"@type":"State","name":"Florida"},{"@type":"State","name":"Maine"},{"@type":"State","name":"Colorado"}],
 "sameAs":["https://www.facebook.com/oviedopharmacyonthepark/","https://www.instagram.com/pharmacyonthepark/"],
 "founder":{"@type":"Person","name":"Ian Tasman","jobTitle":"Owner and Pharmacist"},"foundingDate":"2022"}
AREAS_SERVED={"area-orlando": ["Orlando", "Winter Park", "Maitland"], "area-east-orlando": ["Orlando", "Oviedo"], "area-seminole": ["Winter Springs", "Casselberry", "Longwood", "Lake Mary", "Sanford", "Chuluota", "Altamonte Springs", "Oviedo"], "area-florida": None}
def fix_links(h):
  def r(m):
    k=m.group(1)
    return 'href="'+URL[k]+'"' if k in URL else ('href="'+EXTRA[k]+'"' if k in EXTRA else m.group(0))
  return re.sub(r'href="#([a-z-]+)"',r,h)
def unhtml(x): return re.sub('<.*?>','',x).replace('&lt;','<').replace('&gt;','>').replace('&amp;','&')
faq=[{"@type":"Question","name":unhtml(q),"acceptedAnswer":{"@type":"Answer","text":unhtml(a)}} for q,a in re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>',pages['home'])]
esc=lambda x:x.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')
# Shipping and return details for Product offers (Google merchant listings). Keep in line with the
# /shipping-policy/ and /returns-and-refunds/ pages: we ship only to FL, ME and CO; compounds are ready
# the same day to 24 hours; standard shipping $10, next day in Florida; dispensed prescriptions can't be returned (Florida law).
_rate={"@type":"MonetaryAmount","value":"10.00","currency":"USD"}  # standard shipping, non-refrigerated items (owner, 12/3/26)
_handling={"@type":"QuantitativeValue","minValue":0,"maxValue":1,"unitCode":"DAY"}
LD_SHIPPING=[{"@type":"OfferShippingDetails","shippingRate":_rate,"shippingDestination":{"@type":"DefinedRegion","addressCountry":"US","addressRegion":"FL"},"deliveryTime":{"@type":"ShippingDeliveryTime","handlingTime":_handling,"transitTime":{"@type":"QuantitativeValue","minValue":1,"maxValue":1,"unitCode":"DAY"}}},
  {"@type":"OfferShippingDetails","shippingRate":_rate,"shippingDestination":{"@type":"DefinedRegion","addressCountry":"US","addressRegion":["ME","CO"]},"deliveryTime":{"@type":"ShippingDeliveryTime","handlingTime":_handling,"transitTime":{"@type":"QuantitativeValue","minValue":2,"maxValue":3,"unitCode":"DAY"}}}]  # ME/CO transit 2-3 days (owner, 12/5/26)
LD_RETURNS={"@type":"MerchantReturnPolicy","applicableCountry":"US","returnPolicyCategory":"https://schema.org/MerchantReturnNotPermitted","merchantReturnLink":DOMAIN+"/returns-and-refunds/"}
for key,html in pages.items():
  title,desc=META[key]; url=DOMAIN+URL[key]; ld=[business]
  robots='noindex' if key=='notfound' else 'index,follow'
  if key=='ldn':
    for st in ('1 mg','1.5 mg','3 mg','4.5 mg'):
      ld.append({"@context":"https://schema.org","@type":"Product","name":"Low-Dose Naltrexone (LDN) "+st+" Tablets, 90 count","description":"Compounded low-dose naltrexone "+st+" tablets prepared from a prescription at Pharmacy on the Park in Oviedo, Florida.","image":DOMAIN+"/forms/tablet.svg","brand":{"@type":"Brand","name":"Pharmacy on the Park"},"offers":{"@type":"Offer","price":"60.00","priceCurrency":"USD","availability":"https://schema.org/InStock","itemCondition":"https://schema.org/NewCondition","url":DOMAIN+"/low-dose-naltrexone/","seller":{"@id":DOMAIN+"/#pharmacy"},"shippingDetails":LD_SHIPPING,"hasMerchantReturnPolicy":LD_RETURNS,"eligibleRegion":[{"@type":"State","name":"Florida"},{"@type":"State","name":"Maine"},{"@type":"State","name":"Colorado"}]}})
    ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":unhtml(q),"acceptedAnswer":{"@type":"Answer","text":unhtml(a)}} for q,a in re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>',html)]})
  if key.startswith('learn-') or key=='hair-loss':
    h1=unhtml(re.search(r'<h1>(.*?)</h1>',html,re.S).group(1)).strip()
    ld.append({"@context":"https://schema.org","@type":"MedicalWebPage","headline":h1,"name":h1,"description":desc,"url":url,"datePublished":PUBDATE.get(key,"2026-11-16"),"dateModified":PUBDATE.get(key,"2026-11-16"),"lastReviewed":PUBDATE.get(key,"2026-11-16"),"reviewedBy":{"@type":"Person","name":"Ian Tasman, PharmD","jobTitle":"Owner and pharmacist"},"author":{"@type":"Organization","name":"Pharmacy on the Park","url":DOMAIN+"/"},"publisher":{"@id":DOMAIN+"/#pharmacy"},"image":DOMAIN+"/og-image.png","inLanguage":"en-US"})
  if key.startswith('area-'):
    cities=AREAS_SERVED[key]
    ld.append({"@context":"https://schema.org","@type":"Service","serviceType":"Compounding pharmacy","name":title,"description":desc,"url":url,"provider":{"@id":DOMAIN+"/#pharmacy"},"areaServed":([{"@type":"City","name":c,"containedInPlace":{"@type":"State","name":"Florida"}} for c in cities] if cities else [{"@type":"State","name":"Florida"},{"@type":"State","name":"Maine"},{"@type":"State","name":"Colorado"}])})
  if key.startswith('area-') or key.startswith('learn-') or key.startswith('vet-') or key in ('veterinary','hair-loss','vegan-capsules'):
    qa=re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>',html)
    if qa: ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":unhtml(q),"acceptedAnswer":{"@type":"Answer","text":unhtml(a)}} for q,a in qa]})
  if key=='home':
    ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":faq})
  else:
    c=[{"@type":"ListItem","position":1,"name":"Home","item":DOMAIN+"/"}]
    if key in TOP: c.append({"@type":"ListItem","position":2,"name":NAMES[TOP[key]],"item":DOMAIN+URL[TOP[key]]})
    c.append({"@type":"ListItem","position":len(c)+1,"name":NAMES[key],"item":url})
    ld.append({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":c})
  head=f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#005687">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Pharmacy on the Park">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMAIN}/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="geo.region" content="US-FL"><meta name="geo.placename" content="Oviedo">
'''+GA+''.join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False)+'</script>\n' for x in ld)
  p=prefix.replace('<title>Pharmacy on the Park</title>\n',''); i=p.index('</style>')+8
  page=fix_links(head+p[:i]+'\n</head>\n<body>\n'+p[i:]+html+suffix+'\n</body>\n</html>\n')
  top=TOP.get(key,key)
  page=page.replace(f'<a class="nl" href="{URL[top]}">',f'<a class="nl" href="{URL[top]}" aria-current="page">',1)
  if key in TOP: page=page.replace(f'<a href="{URL[key]}">',f'<a href="{URL[key]}" aria-current="page">',1)
  for a,b in [("window.addEventListener('hashchange', show); show();",""),("  form.addEventListener('submit', function(e){","  if(form) form.addEventListener('submit', function(e){"),('alt="Pharmacy on the Park"','alt="Pharmacy on the Park logo" width="254" height="104"')]:
    assert a in page, a; page=page.replace(a,b)
  if key!='medications': page=page.replace(LIBJSON,'null')
  d='_site'+URL[key]; os.makedirs(d,exist_ok=True); open(d+'index.html','w').write(page)
# ---- one page per medication ----
LIB=json.loads(LIBJSON)
tmpl=open('_site/medications/index.html').read()
hs=tmpl.index('<div class="page on" id="p-medications">'); he=tmpl.index('<section class="cta-band">')
MEDURLS=[]
def slug(n): return re.sub(r'^-|-$','',re.sub(r'[^a-z0-9]+','-',n.lower().replace('&','and').replace("'",'')))   # same as catSlug() in site.tpl.html
from urllib.parse import quote
from playwright.sync_api import sync_playwright
with sync_playwright() as _p:
  _b=_p.chromium.launch(); _pg=_b.new_page()
  _pg.goto('file://'+os.path.abspath('_site/medications/index.html')); _pg.wait_for_timeout(300)
  BODIES=_pg.evaluate("(()=>{const o={}; (window.__LIB||[]).forEach(x=>{o[x.id]=window.renderDrug(x)}); return o;})()")
  _b.close()
assert len(BODIES)==len(LIB), (len(BODIES),len(LIB))
for x in LIB:
  nm=x['name']; base=re.sub(r'\s*\(.*?\)','',nm)
  pets_only=x['aud']==['pets']
  FM={'Cream':'cream','Ointment':'cream','Gel':'cream','Serum':'cream','Lotion':'cream','Foam':'cream','Paste':'cream','Capsule':'capsule','Slow-release capsule':'capsule','Powder':'capsule','Tablet':'tablet','Rapid-dissolve tablet':'rdt','Troche':'troche','Oral liquid':'suspension','Solution':'suspension','Transdermal gel (PLO)':'plo','Ear pack':'earpack','Chewable treat':'treat','Suppository':'suppository','Vaginal preparation':'pearl','Nasal spray':'nasal','Lollipop':'lollipop','Mouthwash':'mouthwash'}
  f0=(x['forms'] or ['Capsule'])[0]
  FIMG='/forms/'+(('suspension-pet' if pets_only else 'suspension') if f0=='Flavored oral suspension' else FM.get(f0,'capsule'))+'.svg'
  who=' and '.join('pets' if a=='pets' else 'people' for a in x['aud'])
  title=f"{base} Compounding in Oviedo, FL | Pharmacy on the Park"
  forms=', '.join(x['forms']) or 'custom forms'
  desc=f"{base}: {x['uses']} Compounded for {who} as {forms.lower()}. Pharmacy on the Park, Oviedo, FL. Call 407-977-9779."
  if len(desc)>300: desc=desc[:297].rsplit(' ',1)[0]+'...'
  pq=quote(base+(' AND (dogs OR cats)' if pets_only else '')); dq=quote(base)
  chips=lambda L:''.join(f'<span>{esc(v)}</span>' for v in L)
  body='<div class="page on" id="p-med">'+BODIES[x['id']]+'</div>\n\n'
  page=tmpl[:hs]+body+tmpl[he:]
  page=page.replace(LIBJSON,'null')
  u='/medications/'+x['id']+'/'; url=DOMAIN+u
  page=re.sub(r'<title>.*?</title>','<title>'+esc(title)+'</title>',page,1)
  page=re.sub(r'<meta name="description" content=".*?">','<meta name="description" content="'+esc(desc)+'">',page,1)
  page=re.sub(r'<meta property="og:title" content=".*?">','<meta property="og:title" content="'+esc(title)+'">',page,1)
  page=re.sub(r'<meta property="og:description" content=".*?">','<meta property="og:description" content="'+esc(desc)+'">',page,1)
  page=page.replace('<link rel="canonical" href="'+DOMAIN+'/medications/">','<link rel="canonical" href="'+url+'">').replace('<meta property="og:url" content="'+DOMAIN+'/medications/">','<meta property="og:url" content="'+url+'">')
  crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":DOMAIN+"/"},{"@type":"ListItem","position":2,"name":"Medication Library","item":DOMAIN+"/medications/"},{"@type":"ListItem","position":3,"name":x['catName'],"item":DOMAIN+'/medications/category/'+slug(x['catName'])+'/'},{"@type":"ListItem","position":4,"name":nm,"item":url}]}
  page=re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>','<script type="application/ld+json">'+json.dumps(crumbs,ensure_ascii=False)+'</script>',page,1,flags=re.S)
  who2='veterinarian' if pets_only else 'prescriber'
  faq={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in [tuple(f) for f in x.get('faqs',[])]+[(f"What is {base}?",x['how']),("What is it used for?",x['uses']),("What are the common side effects?",x['side']),("Who should use caution?",x['avoid']),("Are compounded medications FDA-approved?","No. Compounded medications are prepared for an individual patient from a prescription and are not FDA-approved or commercially manufactured."),("Do I need a prescription?",f"Yes. Your {who2} sends the prescription to Pharmacy on the Park.")]]}
  page=page.replace('</head>','<script type="application/ld+json">'+json.dumps(faq,ensure_ascii=False)+'</script>\n</head>',1)
  os.makedirs('_site'+u,exist_ok=True); open('_site'+u+'index.html','w').write(page); MEDURLS.append(u)
# ---- browse pages: by category, dosage form and audience (plain HTML links so search engines find every medication) ----
BR=json.load(open('src/browse.json'))
FM2={'Cream':'cream','Ointment':'cream','Gel':'cream','Serum':'cream','Lotion':'cream','Foam':'cream','Paste':'cream','Capsule':'capsule','Slow-release capsule':'capsule','Powder':'capsule','Tablet':'tablet','Rapid-dissolve tablet':'rdt','Troche':'troche','Oral liquid':'suspension','Solution':'suspension','Transdermal gel (PLO)':'plo','Ear pack':'earpack','Chewable treat':'treat','Suppository':'suppository','Vaginal preparation':'pearl','Nasal spray':'nasal','Lollipop':'lollipop','Mouthwash':'mouthwash'}
def thumb(x,f=None):
  if x.get('img') and not f: return '/forms/'+x['img']+'.svg'
  f=f or (x['forms'] or ['Capsule'])[0]
  return '/forms/'+(('suspension-pet' if x['aud']==['pets'] else 'suspension') if f=='Flavored oral suspension' else FM2.get(f,'capsule'))+'.svg'
def card(x,f=None):
  aud=('<span class="c">Combination</span>' if x.get('isCombo') else '')+''.join(f'<span class="{"p" if a=="pets" else ""}">{"Pets" if a=="pets" else "People"}</span>' for a in x['aud'])
  return (f'<article class="med"><img class="thumb" alt="" loading="lazy" width="480" height="360" src="{thumb(x,f)}"><div class="mb"><div class="top"><div><div class="cat">{esc(x["catName"])}</div>'
          f'<h3><a href="/medications/{x["id"]}/">{esc(x["name"])}</a></h3></div><div class="aud">{aud}</div></div><p>{esc(x["uses"])}</p>'
          '<div class="minichips">'+''.join(f'<span>{esc(v)}</span>' for v in x['forms'][:4])+(f'<span>+{len(x["forms"])-4} more</span>' if len(x['forms'])>4 else '')+'</div></div></article>')
def linkrow(items,cur=None):
  cur_attr=' aria-current="page"'
  return '<div class="catchips browse">'+''.join(f'<a href="{u}"{cur_attr if u==cur else ""}>{esc(n)}<small>{c}</small></a>' for n,u,c in items)+'</div>'
CATS=[]
for code,info in BR['cats'].items():
  L=[x for x in LIB if x.get('isCombo')] if code=='__combo' else [x for x in LIB if x['cat']==code]
  name=info.get('name') or L[0]['catName']; CATS.append((code,name,'/medications/category/'+(info.get('slug') or slug(name))+'/',L,info))
FORMP=[]
for f,info in BR['forms'].items():
  L=[x for x in LIB if f in x['forms']]
  if len(L)>=3: FORMP.append((f,f,'/medications/form/'+slug(f.replace('(PLO)','')) +'/',L,info))
AUDP=[(a,info['title'],'/medications/for-'+a+'/',[x for x in LIB if a in x['aud']],info) for a,info in BR['aud'].items()]
CATROW=[(n,u,len(L)) for c,n,u,L,_ in sorted(CATS,key=lambda c:c[1]) if c!='__combo']
FORMROW=[(n,u,len(L)) for _,n,u,L,_ in sorted(FORMP,key=lambda c:c[1])]
AUDROW=[('For '+a,u,len(L)) for a,_,u,L,_ in sorted(AUDP)]
def browse_block(cur=None):
  return ('<section class="band surface"><div class="wrap stack" style="gap:16px"><h2>Browse the medication library</h2>'
          '<h3 style="font-size:1.05rem">By what it\'s used for</h3>'+linkrow(CATROW+[(n,u,len(L)) for c,n,u,L,_ in CATS if c=='__combo'],cur)+
          '<h3 style="font-size:1.05rem">By dosage form</h3>'+linkrow(FORMROW,cur)+
          '<h3 style="font-size:1.05rem">By who it\'s for</h3>'+linkrow(AUDROW,cur)+'</div></section>')
def write_hub(u,title,h1,intro,L,crumb_name,eyebrow,extra=''):
  L=sorted(L,key=lambda x:-x['n'])
  ppl=sum('people' in x['aud'] for x in L); pts=sum('pets' in x['aud'] for x in L)
  stat=f'{len(L)} medications'+(f' · {ppl} for people · {pts} for pets' if ppl and pts else '')
  body=('<div class="page on" id="p-hub"><section class="hero" style="padding-block:clamp(40px,6vw,64px)"><div class="wrap" style="grid-template-columns:1fr"><div class="lead" style="max-width:820px">'
        f'<p class="crumb"><a href="/medications/">Medication library</a> / {esc(crumb_name)}</p><span class="eyebrow">{esc(eyebrow)}</span><h1>{esc(h1)}</h1><p class="lede">{esc(intro)}</p>'
        '<div class="btns"><a class="btn primary" href="/contact/#send-sec"><svg><use href="#i-send"/></svg>Start with a prescription</a><a class="btn ghost" href="tel:+14079779779"><svg><use href="#i-phone"/></svg><span class="nw">407-977-9779</span></a></div></div></div></section>'
        f'<section class="band" style="padding-block:28px 72px"><div class="wrap stack" style="gap:20px"><div class="libmeta"><span>{stat} · Last updated 12/3/26</span></div>{extra}'
        '<div class="libgrid">'+''.join(card(x) for x in L)+'</div>'
        '<p class="note">General information about each active ingredient, not a description of any specific preparation. Compounded medications are not FDA-approved and are not commercially manufactured products and are prepared from a prescription. Uses listed may be off-label. Your prescriber or veterinarian decides whether a medication is right, the dose and the monitoring. Don\'t see a medication? Call us at <span class="nw">407-977-9779</span>.</p></div></section>'
        +browse_block(u)+'</div>\n\n')
  page=tmpl[:hs]+body+tmpl[he:]
  page=page.replace(LIBJSON,'null'); url=DOMAIN+u
  desc=(intro if len(intro)<=155 else intro[:152].rsplit(' ',1)[0]+'...')
  t=title+' | Oviedo, FL'
  page=re.sub(r'<title>.*?</title>','<title>'+esc(t)+'</title>',page,count=1)
  for a,v in [('name="description"',desc),('property="og:title"',t),('property="og:description"',desc)]:
    page=re.sub(r'<meta '+a+r' content=".*?">',lambda m:'<meta '+a+' content="'+esc(v)+'">',page,count=1)
  page=page.replace('<link rel="canonical" href="'+DOMAIN+'/medications/">','<link rel="canonical" href="'+url+'">').replace('<meta property="og:url" content="'+DOMAIN+'/medications/">','<meta property="og:url" content="'+url+'">')
  crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":DOMAIN+"/"},{"@type":"ListItem","position":2,"name":"Medication Library","item":DOMAIN+"/medications/"},{"@type":"ListItem","position":3,"name":crumb_name,"item":url}]}
  page=re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>',lambda m:'<script type="application/ld+json">'+json.dumps(crumbs,ensure_ascii=False)+'</script>',page,count=1,flags=re.S)
  il={"@context":"https://schema.org","@type":"ItemList","name":h1,"numberOfItems":len(L),"itemListElement":[{"@type":"ListItem","position":i+1,"url":DOMAIN+'/medications/'+x['id']+'/',"name":x['name']} for i,x in enumerate(L)]}
  page=page.replace('</head>','<script type="application/ld+json">'+json.dumps(il,ensure_ascii=False)+'</script>\n</head>',1)
  os.makedirs('_site'+u,exist_ok=True); open('_site'+u+'index.html','w').write(page); MEDURLS.append(u)
for code,name,u,L,info in CATS: write_hub(u,info['title'],info['title'],info['intro'],L,name,'Medication library')
for f,name,u,L,info in FORMP: write_hub(u,info['title'],info['title'],info['intro'],L,name,'Dosage form')
for a,name,u,L,info in AUDP:
  sub='<h2 style="font-size:1.3rem">By category</h2>'+linkrow(sorted({(c[1],c[2],sum(a in x['aud'] for x in c[3])) for c in CATS if c[0]!='__combo' and any(a in x['aud'] for x in c[3])}))
  write_hub(u,info['title'],info['title'],info['intro'],L,name,'Medication library',sub)
# add the same browse links to the main library page
# the library page only needs the card and search fields; the full text lives on each medication's own page
SLIM=json.dumps([{k:v for k,v in x.items() if k in ('id','name','cat','catName','aud','uses','side','forms','flavors','flavorMore','combos','isCombo','img','n')} for x in LIB],ensure_ascii=False)
lib=open('_site/medications/index.html').read(); assert LIBJSON in lib; lib=lib.replace(LIBJSON,SLIM); k=lib.rindex('</div>',0,lib.index('<div class="page" id="p-med">'))
open('_site/medications/index.html','w').write(lib[:k]+browse_block('/medications/')+lib[k:])
# Old medication URLs that were renamed: send visitors (and search engines) to the new page
for old_id,new_id in {'scream-cream':'topical-sildenafil-cream-for-women'}.items():
  os.makedirs('_site/medications/'+old_id,exist_ok=True)
  nu='/medications/'+new_id+'/'
  open('_site/medications/'+old_id+'/index.html','w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="{DOMAIN}{nu}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={nu}"></head><body><p>This page moved to <a href="{nu}">{nu}</a>.</p></body></html>\n')
# Parent folders of the browse pages have no page of their own; Google tried /medications/category/ (Search Console 404,
# 12/3/26). Send them to the medication library, which links every category and form.
for old in ('/medications/category/','/medications/form/'):
  os.makedirs('_site'+old,exist_ok=True); nu='/medications/'
  if not os.path.exists('_site'+old+'index.html'):
    open('_site'+old+'index.html','w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="{DOMAIN}{nu}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={nu}"></head><body><p>This page moved to <a href="{nu}">{nu}</a>.</p></body></html>\n')
shutil.copytree('src/logos','_site/logos'); shutil.copytree('src/forms','_site/forms'); shutil.copytree('src/photos','_site/photos')
os.makedirs('_site/media',exist_ok=True); open('_site/media/README.txt','w').write('Retail page background video: save a short, silent, looping clip of your nonsterile compounding lab here as compounding-nonsterile.mp4 (MP4/H.264, 10-30 seconds, under 10 MB, 1920x1080). It plays softly behind the Retail Pharmacy banner. Until the file is here, the banner shows without video.\n')
os.makedirs('_site/downloads',exist_ok=True); shutil.copy('src/downloads/hrt-order-form.pdf','_site/downloads/hrt-order-form.pdf')
# Retail banner video: copy it if provided; otherwise drop the <video> so browsers and Google don't request a missing file
if os.path.isfile('src/media/compounding-nonsterile.mp4'): shutil.copy('src/media/compounding-nonsterile.mp4','_site/media/compounding-nonsterile.mp4')
else:
  _rp='_site/retail-pharmacy/index.html'; _t=open(_rp).read(); open(_rp,'w').write(re.sub(r'<video class="herovid".*?</video>','',_t,flags=re.S))
# GitHub Pages shows /404.html for any missing page. It is served at whatever URL was missing, so it must not
# point search engines at /404/ (which doesn't exist) through a canonical link, og:url or breadcrumb.
shutil.move('_site/404/index.html','_site/404.html'); os.rmdir('_site/404')
_t=open('_site/404.html').read()
_t=re.sub(r'<link rel="canonical"[^>]*>\n?','',_t); _t=re.sub(r'<meta property="og:url"[^>]*>\n?','',_t)
_t=re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>','',_t,flags=re.S)
open('_site/404.html','w').write(_t)
open('_site/robots.txt','w').write(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")
open('_site/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{DOMAIN}{u}</loc><lastmod>{"2026-12-02" if u=="/low-dose-naltrexone/" else "2026-11-16"}</lastmod><priority>{"1.0" if u in ("/","/low-dose-naltrexone/") else ("0.6" if u.count("/")>2 and u.startswith("/medications/") else "0.8")}</priority></url>\n' for u in [v for k,v in URL.items() if k!='notfound']+MEDURLS)+'</urlset>\n')
print('built')
