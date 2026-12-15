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
  const heading=page.getByText("ECG · Waveform analysis",{exact:true});
  await heading.click();
  await expect(page.getByText(/72 bpm/)).toBeVisible();
  await page.getByRole("button",{name:/Fixture Two/}).click();
  await expect(page.getByText(/72 bpm/)).toHaveCount(0);
  await heading.click();
  await expect(page.getByText(/Cannot read ECG history/)).toBeVisible();
  await expect(page.getByText(/72 bpm/)).toHaveCount(0);
});
