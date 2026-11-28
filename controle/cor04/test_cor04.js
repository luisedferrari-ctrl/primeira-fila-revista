// Concatenate Code.gs.template and this runner. Pure fixtures only; no API, Drive, or trigger calls.
const checks=c04FixtureTests_(); console.log(JSON.stringify(checks,null,2)); if(checks.some(x=>!x.ok))throw Error('COR04 tests failed');
