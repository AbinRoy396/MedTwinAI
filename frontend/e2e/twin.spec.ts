import {expect, test} from "@playwright/test";

import AxeBuilder from "@axe-core/playwright";
const sizes=[[320,568],[360,800],[390,844],[430,932],[768,1024],[1024,768],[1366,768],[1440,900],[1920,1080]];
test("research journal preserves retry identity, distinguishes historical replay and handles conflicts", async ({page})=>{
  const web=process.env.MEDTWIN_WEB_URL??"http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const encounter="26d26da0-14cf-45cd-87ce-7dd61b00158a";
  const writes:Record<string,unknown>[]=[];
  const evidenceQueries:string[]=[];
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    const answer=(json:unknown,status=200)=>route.fulfill({headers,json,status});
    if(path==="/auth/session")return answer({enabled:true,user:{username:"demo",role:"clinician_reviewer"}});
    if(path==="/patients")return answer([{patient_id:"safety-One",display_name:"Synthetic fixture",age:50}]);
    if(path.endsWith("/experimental-simulation"))return answer([]);
    if(path.endsWith("/experimental-encounters"))return answer({encounter_id:encounter,research_only:true});
    if(path.endsWith(encounter+"/revisions")){
      writes.push(req.postDataJSON());
      if(writes.length===1)return route.abort();
      return writes.length===2?answer({revision:1}):answer({},409);
    }
    if(path.endsWith(encounter+"/snapshot")){
      const cutoff=req.postDataJSON().cutoff;
      return answer({revision:1,output:{history:[{measured_at:"2025-01-01",value:80}],unit:"mL/min/1.73 m²",
        reason:"Insufficient observations",evidence:{cutoff},baseline:{points:[]},disclaimer:"Research only"}});
    }
    if(path.endsWith(encounter+"/evidence")){
      evidenceQueries.push(new URL(req.url()).search);
      return answer({revision:1,as_of:"2025-01-02T00:00:00Z",
      modalities:{lab:{count:1,withheld:0,latest:"2025-01-01"},image:{count:0,withheld:0,latest:null}},
      withdrawn:0,superseded:0,fusion_available:false});
    }
    return answer({},403);
  });
  await page.goto(web);
  await page.getByRole("button",{name:"Review trends",exact:true}).click();
  await page.getByText("Research measurement journal").click();
  await page.getByRole("button",{name:"Create research encounter"}).click();
  await expect(page.getByLabel("Research encounter ID")).toHaveValue(encounter);
  async function identify(){
    await page.getByLabel("Measurement source").fill("fixture");
    await page.getByLabel("Reading reference").fill("r1");
    await page.getByLabel("Measurement time (UTC)").fill("2025-01-01T00:00:00");
  }
  await identify();
  await page.getByLabel(/Recorded value/).fill("80");
  await page.getByRole("button",{name:"Add or correct reading"}).click();
  await expect(page.getByText(/Response unavailable/)).toBeVisible();
  await page.getByRole("button",{name:"Add or correct reading"}).click();
  await expect(page.getByText("Current revision 1")).toBeVisible();
  expect(writes[0]).toEqual(writes[1]);
  await page.getByLabel("Historical cutoff (UTC)").fill("2025-01-02T00:00:00");
  await page.getByRole("button",{name:"Replay at cutoff"}).click();
  await expect(page.getByRole("region",{name:"Journal replay"})).toContainText("2025-01-02T00:00");
  await expect(page.getByLabel("Reading reference")).toHaveCount(0);
  for(let i=0;i<2;i++){
    await page.getByRole("button",{name:"Evidence inventory"}).click();
    await expect(page.getByRole("region",{name:"Research encounter evidence"})).toBeVisible();
  }
  expect(evidenceQueries).toHaveLength(2);
  expect(evidenceQueries[0]).toContain("through_revision=1");
  expect(evidenceQueries[1]).toEqual(evidenceQueries[0]);
  await page.getByRole("button",{name:"Review latest readings"}).click();
  await identify();
  await page.getByLabel("Withdraw this reference").check();
  await page.getByRole("button",{name:"Confirm withdrawal"}).click();
  await expect(page.getByText(/Revision conflict/)).toBeVisible();
  expect(writes[2]).toMatchObject({expected:1,value:null,reference:"r1"});
  await page.getByRole("button",{name:"Evidence inventory"}).click();
  const evidence=page.getByRole("region",{name:"Research encounter evidence"});
  await expect(evidence).toContainText("lab: 1 accepted, 0 withheld");
  await expect(evidence).toContainText("image: 0 accepted, 0 withheld");
  await expect(evidence).toContainText("Fusion remains unavailable.");
});
test("synthetic twin snapshot distinguishes measured history from uncalibrated scenarios", async ({page}) => {
  const web = process.env.MEDTWIN_WEB_URL ?? "http://localhost:3000";
  expect(["localhost","127.0.0.1"]).toContain(new URL(web).hostname);
  const summary = {
    simulation_id:"demo", method_version:"median_pairwise_slope/1.5", status:"experimental",
    created_at:"2025-03-03T08:00:00Z",
    configuration:{indicator:"egfr",horizon_days:90,step_days:30,slope_multiplier:1.2},
  };
  const projection = (rate:number) => ({
    slope_per_day:-rate,
    points:["2025-04-01","2025-05-01","2025-05-31"].map((date,i)=>{
      const estimate=87-rate*(60+30*i);
      return {date,estimate,illustrative_lower:estimate-5,illustrative_upper:estimate+5};
    }),
  });
  const output = {
    explanation:{measurement_bounds:[0,200],relative_percent:[-1.48,-2.31,-3.2]},
    sources:{version:"chart/1",measurement_days:4,medication_records:1,research_events:0,waveform_link:"unverified",image_link:"unverified"},
    timeline:[{date:"2025-02-19",category:"lab_result"},{date:"2025-01-01",category:"medication_start"}],
    history:["2025-01-01","2025-01-21","2025-02-10","2025-03-02"].map((date,i)=>({
      measured_at:date+"T00:00:00Z",value:90-2*i,
    })),
    unit:"mL/min/1.73 m2",excluded:1,difference:-2.4,direction:"lower",
    baseline:projection(.1),alternative:projection(.12),disclaimer:"Synthetic fixture only.",
    evidence:{cutoff:summary.created_at,unavailable_at_cutoff:1,observed_span_days:60,
      quality:{conflicting_utc_dates:0,unknown_source_count:1,missing_units:0},
      personal_baseline:{prior_count:3,prior_mean:88,prior_median:88,prior_sd:2,latest_change:-4,recent_three_mean:86},
      days_since_reading:1,horizon_elapsed:false,longest_gap_days:20,horizon_exceeds_history:true,calibrated:false},
  };
  await page.route("**/*", async route=>{
    const req=route.request(), path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:[{patient_id:"safety-One",display_name:"Synthetic fixture",age:50}]});
    if(path.endsWith("/experimental-simulation"))return route.fulfill({headers,json:[summary]});
    if(path.endsWith("/experimental-simulation/demo"))return route.fulfill({headers,json:{...summary,output}});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  const menu=page.getByText(/Research evidence .* 28 original models/);
  await menu.click();
  const explorer=page.getByRole("region",{name:"Evidence explorer"});
  await explorer.getByLabel("Filter outcome").selectOption("PASS");
  await expect(explorer.getByText("No models match this selection.")).toBeVisible();
  await explorer.getByRole("button",{name:/Numerical/}).click();
  await explorer.getByLabel("Filter outcome").selectOption("PASS");
  await expect(explorer.getByText("6 of 28 models")).toBeVisible();
  for(const [width,height] of sizes){
    await page.setViewportSize({width,height});
    expect(await explorer.evaluate(n=>n.scrollWidth<=n.clientWidth && n.getBoundingClientRect().right<=window.innerWidth)).toBeTruthy();
    if(process.env.V31_SCREENSHOTS==="1") await explorer.locator("..").screenshot({path:"../docs/v31/evidence-"+width+".png"});
  }
  const search=explorer.getByRole("searchbox");
  await search.fill("no_match_fixture");
  await expect(explorer.getByText("No models match this selection.")).toBeVisible();
  await search.clear();
  await explorer.locator("li summary").first().press("Enter");
  await expect(explorer.getByText(/Synthetic check/).first()).toBeVisible();
  const scan=await new AxeBuilder({page}).include('[aria-label="Evidence explorer"]').analyze();
  expect(scan.violations.map(v=>[v.id,v.nodes.map(n=>n.target)])).toEqual([]);
  const opened=page.waitForEvent("popup");
  await explorer.getByRole("button",{name:"PDF preview"}).click();
  const preview=await opened;
  await expect(preview.locator("tbody tr")).toHaveCount(6);
  await expect(preview.locator("body")).not.toContainText("safety-One");
  await expect(preview.locator("h1")).toContainText("No clinical authorization");
  expect((await preview.pdf()).subarray(0,5).toString()).toBe("%PDF-");
  await preview.close();
  for(const format of ["JSON","CSV"]){
    const event=page.waitForEvent("download");
    await explorer.getByRole("button",{name:format,exact:true}).click();
    const file=await event;
    const content=(await import("node:fs")).readFileSync(await file.path(),"utf8");
    expect(content).not.toContain("safety-One");
    expect(format==="JSON"?JSON.parse(content).length:content.split("\r\n").length-1).toBe(6);
  }
  await menu.click();
  await page.getByRole("button",{name:"Review trends",exact:true}).press("Enter");
  await expect(page.getByText(/Digital twin .* Experimental trends/)).toBeFocused();
  const anatomy=page.getByText(/Explore anatomy/);
  await anatomy.press("Enter");
  const zoom=page.getByRole("slider",{name:"Anatomy zoom"});
  await zoom.press("End");
  await expect(zoom).toHaveValue("150");
  await zoom.press("Home");
  await expect(zoom).toHaveValue("75");
  for(let i=0;i<5;i++)await zoom.press("ArrowRight");
  await expect(zoom).toHaveValue("100");
  await page.getByRole("button",{name:"Kidneys",exact:true}).click();
  await page.getByRole("button",{name:"Back view"}).click();
  await page.getByRole("slider",{name:"Rotation in degrees"}).press("ArrowLeft");
  await expect(page.getByText("175\u00b0")).toBeVisible();
  await expect(page.getByText(/Toward the back/)).toBeVisible();
  for(const [width,height] of sizes){
    await page.setViewportSize({width,height});
    const box=anatomy.locator("..");
    expect(await box.evaluate(n=>n.scrollWidth<=n.clientWidth && n.getBoundingClientRect().right<=window.innerWidth)).toBeTruthy();
    if(process.env.V31_SCREENSHOTS==="1")await box.screenshot({path:"../docs/v31/anatomy-"+width+".png"});
  }
  await anatomy.press("Enter");
  await page.getByRole("button",{name:/90 days .* experimental/}).click();
  const evidence=page.getByRole("region",{name:"Simulation evidence"});
  await expect(evidence.getByText(/Uncalibrated/)).toBeVisible();
  await expect(evidence.getByText(/longer than the observed history/)).toBeVisible();
  await expect(evidence.getByText("60 days")).toBeVisible();
  await evidence.getByText("Personal baseline").click();
  await expect(evidence.getByText("Prior mean",{exact:true}).locator("..").getByText("88")).toBeVisible();
  await expect(evidence.getByText(/Unknown sources 1/)).toBeVisible();
  await expect(page.getByText(/Change relative to A -3.2%/)).toBeVisible();
  if(process.env.TWIN_FIXTURE_SCREENSHOT)
    await evidence.locator("..").screenshot({path:process.env.TWIN_FIXTURE_SCREENSHOT});
  await page.getByText("Measurement gaps").click();
  await page.getByText("Model evidence and limits").click();
  await expect(page.getByText("Independent passes")).toBeVisible();
  await expect(evidence.getByText("Days since reading at cutoff")).toBeVisible();
  await expect(page.getByText(/ECG and image links are unverified/)).toBeVisible();
  const timeline=page.getByRole("region",{name:"Snapshot timeline"});
  const filter=timeline.getByLabel("Filter chart entries");
  await filter.selectOption("medication_");
  await expect(timeline.getByText("lab result")).toHaveCount(0);
  await expect(timeline.getByText("medication start")).toBeVisible();
  await filter.selectOption("all");
  for(const [width,height] of sizes){
    await page.setViewportSize({width,height});
    const panel=evidence.locator("..");
    expect(await panel.evaluate(node=>node.getBoundingClientRect().right<=window.innerWidth && node.getBoundingClientRect().left>=0)).toBeTruthy();
    expect(await panel.evaluate(node=>node.scrollWidth<=node.clientWidth)).toBeTruthy();
    if(process.env.V31_SCREENSHOTS==="1")
      await panel.screenshot({path:"../docs/v31/twin-"+width+".png"});
  }
  await expect(evidence.getByText("Excluded by time")).toBeVisible();
  expect(await evidence.evaluate(node=>node.scrollWidth<=node.clientWidth)).toBeTruthy();
});
