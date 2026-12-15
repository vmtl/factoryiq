# FactoryIQ production publication — December 15, 2026

**Public portfolio:** https://factoryiq-opal.vercel.app/  
[Manufacturing](https://factoryiq-opal.vercel.app/manufacturing.html) · [Supplier integration](https://factoryiq-opal.vercel.app/supply-chain.html)

- Vercel project: factoryiq (separate from Ghost Warehouse), production, READY.
- Tested source: [supplier replay run 49641073920](https://github.com/vmtl/factoryiq/actions/runs/49641073920).
- Versioned publication source: commit e8a8dec6aae2ddada17e92deabbdf734c5eede95, public-demo/ three HTML files.
- The three deployed production routes returned HTTP 200 and exactly matched the tested files. Public browser navigation and switching the supplier scenario from 90% to 100% OTIF were checked. No sign-in wall was shown.
- Build duration approximately 2 seconds after initialization. No error/fatal runtime logs returned in the post-deployment check; no external monitoring drains configured.
- Deployment method: static file deployment using Vercel API, not linked auto-deployment from GitHub. To release changes, regenerate and test the site, commit the tested HTML and explicitly redeploy the exact files. No database credentials, functions, or service API calls in the frontend.
- Vercel deployment: dpl_BDfi9jMQ98VvP2yhRC4DpsCLfVPk. Domain verified by Vercel.
- All data synthetic; isolated SUP-003 replay does not edit Ghost Warehouse application, production database, product catalog or historical transactions. No real business outcomes.
