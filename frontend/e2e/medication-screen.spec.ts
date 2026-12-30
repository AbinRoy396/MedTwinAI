import {expect,test} from "@playwright/test";

test("medication evidence is cleared on patient change and denied access",async({page})=>{
  const web=process.env.MEDTWIN_WEB_URL??"http://localhost:3000";
  expect(["127.0.0.1","localhost"]).toContain(new URL(web).hostname);
  const patients=["One","Two"].map(n=>({patient_id:"safety-"+n,display_name:"Fixture "+n,age:50}));
  const result={medications:["metformin","topiramate"].map(name=>({name,ingredient:name,status:"resolved"})),
    warnings:["Verify allergy history"],context:[],pairs:[{left:0,right:1,status:"documented_interaction",
    explanation:"Exposure check",evidence:{product:"metformin",version:103,section:"7",url:"https://dailymed.nlm.nih.gov/"}}]};
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:patients});
    if(path.endsWith("/safety-One/experimental-medication-screen"))
      return route.fulfill({headers,json:{chart:result,history:[{analysis_id:"one",created_at:"2026-01-01",version:"fixture"}]}});
    if(path.endsWith("/experimental-medication-screen/one"))return route.fulfill({headers,json:{result,created_at:"2026-01-01"}});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  const heading=page.getByText("Medication safety · Evidence review",{exact:true});
  await heading.press("Enter");
  await page.getByRole("button",{name:/Open screen/}).click();
  await expect(page.getByRole("link",{name:/DailyMed · metformin/})).toBeVisible();
  await expect(page.getByText("Exposure check")).toBeVisible();
  for(const [width,height] of [[1920,1080],[1366,768],[1024,768],[768,1024],[390,844],[360,800]]){
    await page.setViewportSize({width,height});
    const section=heading.locator("xpath=ancestor::details[1]");
    await expect(section).toBeVisible();
    expect(await section.evaluate(node=>node.getBoundingClientRect().right<=window.innerWidth && node.scrollWidth<=node.clientWidth)).toBeTruthy();
    if(process.env.V25_SCREENSHOTS==="1") await section.screenshot({path:"../docs/v25/medication-screen-"+width+".png"});
  }
  await page.getByRole("button",{name:/Fixture Two/}).click();
  await heading.click();
  await expect(page.getByText(/Cannot read medication history/)).toBeVisible();
  await expect(page.getByText("Exposure check")).toHaveCount(0);
  await expect(page.getByRole("button",{name:/Open screen/})).toHaveCount(0);
});
