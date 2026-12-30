import {expect, test} from "@playwright/test";

test("ECG panel clears the prior patient's history and handles denied access", async ({page})=>{
  const web=process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const patients=["One","Two"].map(name=>({patient_id:"safety-"+name,display_name:"Fixture "+name,age:50}));
  await page.route("**/*", async route=>{
    const req=route.request(), path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:patients});
    if(path==="/digital-twin/safety-One/experimental-ecg")return route.fulfill({headers,json:[{
      analysis_id:"demo",recorded_at:"2026-01-01T00:00:00Z",lead:"II",source_format:"csv",
      quality:"usable",rate_bpm:72,classification_status:"withheld",
    }]});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  await page.getByText(/Release model limitations/).click();
  await expect(page.getByText(/Failed evaluation in v1.6.3/)).toBeVisible();
  await expect(page.getByText(/Validation blocked/)).toBeVisible();
  const heading=page.getByText("ECG · Waveform analysis",{exact:true});
  await heading.click();
  await expect(page.getByText(/72 bpm/)).toBeVisible();
  for(const [width,height] of [[1920,1080],[1366,768],[1024,768],[768,1024],[390,844],[360,800]]){
    await page.setViewportSize({width,height});
    const section=heading.locator("xpath=ancestor::details[1]");
    await expect(section).toBeVisible();
    expect(await section.evaluate(node=>node.getBoundingClientRect().right<=window.innerWidth && node.scrollWidth<=node.clientWidth)).toBeTruthy();
    if(process.env.V25_SCREENSHOTS==="1") await section.screenshot({path:"../docs/v25/ecg-"+width+".png"});
  }
  await page.getByRole("button",{name:/Fixture Two/}).click();
  await expect(page.getByText(/72 bpm/)).toHaveCount(0);
  await heading.click();
  await expect(page.getByText(/Cannot read ECG history/)).toBeVisible();
  await expect(page.getByText(/72 bpm/)).toHaveCount(0);
});

test("ECG history opens a clinician-review measurement report without asserting a diagnosis", async ({page})=>{
  const web=process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const patient={patient_id:"safety-One",display_name:"Fixture One",age:50};
  const recorded_at="2026-01-01T00:00:00Z";
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:[patient]});
    if(path==="/digital-twin/safety-One/experimental-ecg/demo")return route.fulfill({headers,json:{
      analysis_id:"demo",recorded_at,analyzed_at:recorded_at,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      result:{quality:"usable",reason:null,preview:[[0,0],[250,0.3],[500,-0.1]],
        peaks:[250,500],method:"Fixture signal measurement.",limitations:"Fixture only.",
        classification:{status:"withheld",reason:"Not independently validated."},
        measurements:{rate_bpm:72,mean_rr_ms:833,median_rr_ms:833,rr_ms:[833],
          sd_rr_ms:null,rmssd_ms:null}
      }
    }});
    if(path==="/digital-twin/safety-One/experimental-ecg")return route.fulfill({headers,json:[{
      analysis_id:"demo",recorded_at,analyzed_at:recorded_at,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      quality:"usable",rate_bpm:72,classification_status:"withheld"
    }]});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  await page.getByText("ECG · Waveform analysis",{exact:true}).click();
  await page.getByRole("button",{name:/72 bpm/}).click();
  const report=page.getByRole("region",{name:"ECG clinician review report"});
  await expect(report).toBeVisible();
  await expect(report.getByText(/Mean heart rate/)).toBeVisible();
  await expect(report.getByText(/72 bpm/)).toBeVisible();
  await expect(report.getByText(/AI disease\/rhythm classification:/)).toBeVisible();
  await expect(report.getByText(/WITHHELD/)).toBeVisible();
  await expect(report.getByRole("button",{name:"Print / Save as PDF"})).toBeVisible();
  await expect(report.getByText(/not a signed medical report/)).toBeVisible();
});

test("ECG poor-quality recording withholds measurements and diagnosis in clinician report", async ({page})=>{
  const web=process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const recorded_at="2026-01-01T00:00:00Z";
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:[{patient_id:"safety-One",display_name:"Fixture One",age:50}]});
    if(path==="/digital-twin/safety-One/experimental-ecg/poor")return route.fulfill({headers,json:{
      analysis_id:"poor",recorded_at,analyzed_at:recorded_at,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      result:{quality:"insufficient",reason:"No reliable peaks.",preview:[[0,0],[250,0]],
        peaks:[],method:"Fixture signal measurement.",limitations:"Fixture only.",
        classification:{status:"withheld",reason:"Insufficient signal quality."},
        measurements:null}
    }});
    if(path==="/digital-twin/safety-One/experimental-ecg")return route.fulfill({headers,json:[{
      analysis_id:"poor",recorded_at,analyzed_at:recorded_at,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      quality:"insufficient",rate_bpm:null,classification_status:"withheld"
    }]});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  await page.getByText("ECG · Waveform analysis",{exact:true}).click();
  await page.getByRole("button",{name:/No rate/}).click();
  const report=page.getByRole("region",{name:"ECG clinician review report"});
  await expect(report.getByText(/Measurements withheld because signal quality is insufficient/)).toBeVisible();
  await expect(page.getByText(/Measurements unavailable. Record follow-up/)).toBeVisible();
  await expect(page.getByRole("option",{name:"Measurements reviewed"})).toHaveCount(0);
  await expect(report.getByText(/AI disease\/rhythm classification:/)).toBeVisible();
  await expect(report.getByText(/WITHHELD/)).toBeVisible();
  await expect(report.getByText(/Mean heart rate/)).toHaveCount(0);
});

test("ECG clinician review saves an annotation without turning AI output into a diagnosis", async ({page})=>{
  const web=process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const timestamp="2026-01-01T00:00:00Z";
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:[{patient_id:"safety-One",display_name:"Fixture One",age:50}]});
    if(path==="/digital-twin/safety-One/experimental-ecg/demo/reviews"){
      if(req.method()==="POST"){
        const body=req.postDataJSON();
        return route.fulfill({headers,status:201,json:{...body,review_id:"review-1",analysis_id:"demo",reviewed_by:"demo",created_at:timestamp}});
      }
      const offset=new URL(req.url()).searchParams.get("offset");
      const count=offset==="50"?1:50;
      return route.fulfill({headers,json:Array.from({length:count},(_,i)=>({
        review_id:"fixture-"+(Number(offset)+i),analysis_id:"demo",reviewed_by:"demo",
        disposition:"needs_follow_up",notes:offset?"Older fixture":"Fixture "+i,created_at:timestamp
      }))});
    }
    if(path==="/digital-twin/safety-One/experimental-ecg/demo")return route.fulfill({headers,json:{
      analysis_id:"demo",recorded_at:timestamp,analyzed_at:timestamp,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      result:{quality:"usable",reason:null,preview:[[0,0],[250,0.3],[500,-0.1]],
        peaks:[250,500],method:"Fixture signal measurement.",limitations:"Fixture only.",
        classification:{status:"withheld",reason:"Not independently validated."},
        measurements:{rate_bpm:72,mean_rr_ms:833,median_rr_ms:833,rr_ms:[833],sd_rr_ms:null,rmssd_ms:null}
      }
    }});
    if(path==="/digital-twin/safety-One/experimental-ecg")return route.fulfill({headers,json:[{
      analysis_id:"demo",recorded_at:timestamp,analyzed_at:timestamp,lead:"II",source_format:"csv",
      sampling_hz:250,sample_count:2500,input_unit:"mV",version:"test-fixture",
      quality:"usable",rate_bpm:72,classification_status:"withheld"
    }]});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  await page.getByText("ECG · Waveform analysis",{exact:true}).click();
  await page.getByRole("button",{name:/72 bpm/}).click();
  const panel=page.getByRole("region",{name:"Clinician ECG review"});
  await expect(panel.getByText(/Research annotations only/)).toBeVisible();
  await panel.getByRole("button",{name:"Load older annotations"}).click();
  await expect(panel.getByText("Older fixture")).toBeVisible();
  await expect(panel.getByRole("button",{name:"Load older annotations"})).toHaveCount(0);
  await panel.getByRole("textbox",{name:"Clinician notes"}).fill("Measurement review completed; no diagnostic inference.");
  await panel.getByRole("button",{name:"Save clinician review"}).click();
  await expect(panel.getByText("Measurement review completed; no diagnostic inference.")).toBeVisible();
  await expect(page.getByRole("region",{name:"ECG clinician review report"}).getByText(/WITHHELD/)).toBeVisible();
});
