import {expect,test} from "@playwright/test";

test("research metrics stay scoped when the selected patient changes",async({page})=>{
  const web=process.env.MEDTWIN_WEB_URL??"http://localhost:3000";
  expect(["127.0.0.1","localhost"]).toContain(new URL(web).hostname);
  const patients=["One","Two"].map(n=>({patient_id:"safety-"+n,display_name:"Fixture "+n,age:50}));
  const fixture={version:"Fixture model",dataset:"Fictional UI fixture",available:false,
    test:{n:2,positive:1,accuracy:.5,precision:null,sensitivity:0,specificity:1,f1:0,roc_auc:.5,average_precision:.5,
      brier:.25,matrix:[[1,0],[1,0]]}};
  await page.route("**/*",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    if(!["fetch","xhr"].includes(req.resourceType()))return route.continue();
    const headers={"access-control-allow-origin":new URL(web).origin,"access-control-allow-credentials":"true"};
    if(path==="/auth/session")return route.fulfill({headers,json:{enabled:true,user:{username:"demo",role:"clinician_reviewer"}}});
    if(path==="/patients")return route.fulfill({headers,json:patients});
    if(path.endsWith("/safety-One/experimental-v15"))
      return route.fulfill({headers,json:{models:{stroke:fixture,sepsis:fixture},history:[]}});
    return route.fulfill({headers,status:403,json:{detail:"Unavailable"}});
  });
  await page.goto(web);
  const heading=page.getByText("Research lab · Stroke and sepsis",{exact:true});
  await heading.press("Enter");
  await expect(page.getByText(/Fictional UI fixture/)).toBeVisible();
  await expect(page.getByRole("button",{name:"Score and save scenario"})).toBeDisabled();
  await page.getByRole("button",{name:/Fixture Two/}).click();
  await heading.click();
  await expect(page.getByText(/Research unavailable/)).toBeVisible();
  await expect(page.getByText(/Fictional UI fixture/)).toHaveCount(0);
});
