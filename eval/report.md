# Analytics Co-pilot — Evaluation Report

_Generated: 2026-05-08 10:57:04_

## Headline metrics

| Metric | Value |
|---|---|
| Questions | 20 |
| Retrieval hit rate | 14/20 = 70% |
| Mean topic coverage | 85% |
| Latency p50 | 4.76 s |
| Latency p95 | 5.94 s |
| Latency mean | 4.65 s |
| Total tokens consumed | 17,855 |
| Errors | 0 |

## By category

| Category | n | retrieval hits | hit rate | topic coverage |
|---|---|---|---|---|
| compensation | 3 | 3 | 100% | 100% |
| customer-focus | 1 | 0 | 0% | 100% |
| engineering | 3 | 2 | 67% | 83% |
| hiring | 1 | 1 | 100% | 50% |
| ops | 2 | 2 | 100% | 100% |
| people | 1 | 1 | 100% | 100% |
| product | 2 | 0 | 0% | 100% |
| remote-work | 2 | 2 | 100% | 100% |
| story | 1 | 1 | 100% | 50% |
| structure | 1 | 0 | 0% | 100% |
| tooling | 1 | 1 | 100% | 100% |
| values | 2 | 1 | 50% | 25% |

## Failure modes

### Retrieval miss
Expected source not in top-5. Indicates either the corpus lacks the page or retrieval ranks something else higher.
- **Q:** Why does PostHog exist?
  - expected URL containing: `['why-does-posthog-exist']`
  - actually retrieved: `['/handbook/marketing/open-source-sponsorship', '/handbook/brand/press', '/handbook/company/culture', '/handbook/content/posthog-style-guide', '/handbook/company/small-teams']`
- **Q:** What is PostHog's engineering philosophy?
  - expected URL containing: `['world-class-engineering']`
  - actually retrieved: `['/handbook/exec/all-hands-topics', '/handbook/why-does-posthog-exist', '/handbook/growth/sales/new-sales', '/handbook/company/small-teams', '/handbook/product/product-team']`
- **Q:** How does PostHog decide what products to build?
  - expected URL containing: `['which-products']`
  - actually retrieved: `['/handbook/product/product-team', '/handbook/growth/sales/new-sales', '/handbook/product/product-manager-role', '/handbook/exec/all-hands-topics', '/handbook']`
- **Q:** Why does PostHog keep prices low?
  - expected URL containing: `['low-prices']`
  - actually retrieved: `['/handbook/strategy/investors', '/handbook/marketing/open-source-sponsorship', '/handbook/strategy/investors', '/handbook/people/spending-money', '/handbook/how-we-make-money']`
- **Q:** What does 'wide company with small teams' mean?
  - expected URL containing: `['wide-company']`
  - actually retrieved: `['/handbook/company/small-teams', '/handbook/company/culture', '/handbook/company/small-teams', '/handbook/company/small-teams', '/handbook/company/small-teams']`
- **Q:** How does PostHog make users happy?
  - expected URL containing: `['making-users-happy']`
  - actually retrieved: `['/handbook/brand/style-guide', '/handbook/company/culture', '/handbook', '/handbook/how-we-get-users', '/handbook/brand/press']`

## Per-question detail

### Q1. Why does PostHog exist?
- category: `values`
- retrieval: MISS (matched: `[]`)
- topic coverage: 0% (hit: `[]`, missed: `['product engineers', 'build']`)
- latency: 4.80s (retrieve 1.15s, generate 3.64s)
- tokens: 888
- top-5 retrieved: `['/handbook/marketing/open-source-sponsorship', '/handbook/brand/press', '/handbook/company/culture', '/handbook/content/posthog-style-guide', '/handbook/company/small-teams']`

**Answer:**

> PostHog exists as an open-source developer platform aimed at helping software teams understand user behavior through various analytics tools. Its mission is to enable companies to self-host their data, thereby eliminating the need to send data externally [2]. 
> 
> Additionally, PostHog is committed to supporting the open-source community by sponsoring key projects that are essential for its operations and by providing team members with a budget to sponsor projects that have been beneficial to them [1]. The overarching goal of PostHog is to increase the number of successful products in the world, fostering an environment of speed, autonomy, and innovation [5].

### Q2. What does 'why not now' mean at PostHog?
- category: `values`
- retrieval: HIT (matched: `['values']`)
- topic coverage: 50% (hit: `['ownership']`, missed: `['proactively']`)
- latency: 4.16s (retrieve 1.71s, generate 2.45s)
- tokens: 755
- top-5 retrieved: `['/handbook/company/culture', '/handbook/company/values', '/handbook/company/values', '/handbook/brand/press', '/handbook/help']`

**Answer:**

> 'Why not now?' at PostHog means taking proactive action to get things done immediately rather than waiting for consensus or the right moment. It emphasizes focusing on shipping valuable work for customers and the company without needing buy-in from others. The philosophy encourages ownership and experimentation, suggesting that trying something out is often more effective than extensive planning or debate. The idea is to prioritize immediate action over waiting for future opportunities, reinforcing a culture of learning through doing rather than hypothesizing [2].

### Q3. How does PostHog organize engineering teams?
- category: `engineering`
- retrieval: HIT (matched: `['small-teams']`)
- topic coverage: 50% (hit: `['engineers']`, missed: `['small teams']`)
- latency: 4.86s (retrieve 0.82s, generate 4.04s)
- tokens: 1026
- top-5 retrieved: `['/handbook/company/small-teams', '/handbook/why-does-posthog-exist', '/handbook/product/product-manager-role', '/handbook/product/product-team', '/handbook/engineering/operations/on-call-rotation']`

**Answer:**

> PostHog organizes its engineering teams to promote speed, autonomy, and innovation. The company initially operated as a flat organization, allowing engineers to see the direct impact of their work. As the company grows, it aims to maintain this sense of ownership despite the challenges of scaling [1].
> 
> Engineers at PostHog choose their own projects based on shared context provided by product managers (PMs), who do not own the roadmap or feature priorities. Instead, PMs articulate problems, surface data, and make trade-offs visible. When significant decisions are needed, the PM collaborates with the team lead to appoint a decision-maker [3]. 
> 
> The engineering organization is product-minded, with engineers responsible for sprint planning and defining solutions. PMs support engineers by providing context on product usage, competitive landscape, and user feedback [4]. 
> 
> Additionally, every engineer is accountable for maintaining their team's services and systems, which includes tracking performance metrics and participating in a global on-call rotation [5].

### Q4. What does the developer experience team do?
- category: `engineering`
- retrieval: HIT (matched: `['developer-experience']`)
- topic coverage: 100% (hit: `['tooling', 'build']`, missed: `[]`)
- latency: 4.76s (retrieve 0.64s, generate 4.13s)
- tokens: 735
- top-5 retrieved: `['/handbook/engineering/developer-experience', '/handbook/engineering/developer-experience', '/handbook/why-does-posthog-exist', '/handbook/engineering/feature-ownership', '/handbook/why-does-posthog-exist']`

**Answer:**

> The Developer Experience (DevEx) team at PostHog is responsible for managing shared developer tooling and workflows that impact all product teams. Their focus includes local development, continuous integration (CI), builds, framework upgrades, codebase structure, type systems, and migration safety. Essentially, if it affects the speed and safety with which engineers can work on code and ship it, it falls under the DevEx team's purview [1].
> 
> Additionally, the team encourages communication regarding any issues that slow down development, such as flaky tests or slow builds, and they should be involved early in discussions about decisions affecting shared tooling, CI, or code architecture [2]. Their mission aligns with PostHog's broader goal of equipping every developer to build successful products [3].

### Q5. What is PostHog's engineering philosophy?
- category: `engineering`
- retrieval: MISS (matched: `[]`)
- topic coverage: 100% (hit: `['engineers', 'ship']`, missed: `[]`)
- latency: 4.07s (retrieve 0.47s, generate 3.60s)
- tokens: 1026
- top-5 retrieved: `['/handbook/exec/all-hands-topics', '/handbook/why-does-posthog-exist', '/handbook/growth/sales/new-sales', '/handbook/company/small-teams', '/handbook/product/product-team']`

**Answer:**

> PostHog's engineering philosophy emphasizes supporting product engineers by providing a comprehensive toolset that simplifies the integration of various functionalities into one product, thereby reducing the workload associated with managing multiple tools [2]. The company is structured to promote speed, autonomy, and innovation, avoiding traditional hierarchical barriers that can hinder communication and slow down processes [4]. 
> 
> Engineers at PostHog are empowered to take ownership of their work, as they are involved in sprint planning and defining solutions, reflecting a product-minded approach within the engineering organization [5]. This structure aims to enhance the visibility of individual contributions and maintain a sense of ownership, even as the company grows [4]. Overall, PostHog's mission is to help engineers build better products, aligning its engineering practices with this goal [1].

### Q6. How does PostHog decide what products to build?
- category: `product`
- retrieval: MISS (matched: `[]`)
- topic coverage: 100% (hit: `['product']`, missed: `[]`)
- latency: 4.86s (retrieve 0.52s, generate 4.34s)
- tokens: 1091
- top-5 retrieved: `['/handbook/product/product-team', '/handbook/growth/sales/new-sales', '/handbook/product/product-manager-role', '/handbook/exec/all-hands-topics', '/handbook']`

**Answer:**

> PostHog decides what products to build through a collaborative process involving product managers (PMs) and engineers. PMs provide context regarding product usage, competitive landscape, and user feedback, which helps inform decisions on product development [1], [3]. Engineers, who own sprint planning and solution specification, choose what to work on next based on this shared context [1], [3]. 
> 
> The PM's role includes running growth reviews for products with product-market fit, organizing user interviews, and coaching product engineers [1]. When significant decisions need to be made, such as those related to positioning or pricing, the PM collaborates closely with the team lead to select a decision-maker who will see the decisions through [3]. 
> 
> Overall, the decision-making process is designed to be asynchronous and autonomous, allowing for flexibility and input from various team members [3].

### Q7. Why does PostHog keep prices low?
- category: `product`
- retrieval: MISS (matched: `[]`)
- topic coverage: 100% (hit: `['price', 'customers']`, missed: `[]`)
- latency: 4.79s (retrieve 0.55s, generate 4.25s)
- tokens: 924
- top-5 retrieved: `['/handbook/strategy/investors', '/handbook/marketing/open-source-sponsorship', '/handbook/strategy/investors', '/handbook/people/spending-money', '/handbook/how-we-make-money']`

**Answer:**

> PostHog keeps prices low for several reasons. First, it operates with razor-thin margins, covering costs through scale rather than high prices, similar to a utility model [1]. The pricing strategy is designed to match the cheapest major competitor, simplifying the decision-making process for customers [1]. Additionally, PostHog offers generous free tiers for all products, allowing users to try them without any upfront cost or sales interaction, which enhances transparency [1].
> 
> PostHog also differentiates itself from traditional SaaS companies by avoiding price increases and instead opting for price cuts when possible [3]. This approach is part of a broader strategy to maintain a sustainable business model without relying on loss leaders or risky financial practices, ensuring the company remains stable and avoids layoffs [3]. Furthermore, by selling multiple products over time, PostHog can maintain low prices while still achieving growth through word-of-mouth referrals [5].

### Q8. What is PostHog's approach to security?
- category: `ops`
- retrieval: HIT (matched: `['security']`)
- topic coverage: 100% (hit: `['security']`, missed: `[]`)
- latency: 4.42s (retrieve 0.52s, generate 3.89s)
- tokens: 987
- top-5 retrieved: `['/handbook/company/security-advisories', '/handbook/company/security-advisories', '/handbook/company/security', '/handbook/company/post-mortems/2025-11-26-shai-hulud-attack', '/handbook/company/security-advisories']`

**Answer:**

> PostHog's approach to security includes a comprehensive and proactive security program. Key elements of this program are:
> 
> 1. Regular security audits, architecture reviews, and penetration testing to identify and address vulnerabilities.
> 2. Automated code and infrastructure as code (IaC) linting to ensure code quality and security.
> 3. A responsible disclosure program that encourages reporting of security issues.
> 4. Proactive vulnerability monitoring to stay ahead of potential threats.
> 5. Transparent communication with the community regarding security matters [1].
> 
> PostHog emphasizes that security is a shared responsibility among users and staff. They recommend using PostHog Cloud for enhanced security, enabling strong authentication methods like multi-factor authentication and SSO, and regularly reviewing access permissions to adhere to the principle of least privilege [2].
> 
> Additionally, PostHog maintains a robust security program to meet compliance needs for customers with GDPR, SOC 2, or CCPA obligations, ensuring that customer data is processed securely and that personal information is not exposed [3][4]. They also maintain a page for security advisories and Common Vulnerabilities and Exposures (CVEs) to keep users informed about security issues [5].

### Q9. How does PostHog handle support and incidents?
- category: `ops`
- retrieval: HIT (matched: `['support']`)
- topic coverage: 100% (hit: `['incident', 'support']`, missed: `[]`)
- latency: 5.31s (retrieve 0.68s, generate 4.63s)
- tokens: 879
- top-5 retrieved: `['/handbook/growth/sales/communications-templates-incidents', '/handbook/support/customer-support', '/handbook/cs-and-onboarding/onboarding-success-plan', '/handbook/engineering/operations/post-mortems', '/handbook/engineering/operations/support-hero']`

**Answer:**

> PostHog prioritizes keeping customers informed during incidents by providing honest and timely updates through channels like Slack, email, and occasionally SMS for high-touch accounts. The communication aims to be transparent, human, and proactive, sharing what is known and what is not in plain language [1].
> 
> Customers can reach PostHog support through several channels, including creating a support ticket directly within the PostHog app. This method populates Zendesk with helpful context for troubleshooting, enhancing the experience for both users and engineers [2]. 
> 
> PostHog also emphasizes rapid response, promising same-day replies to inquiries, proactive guidance, and direct issue resolution by support staff, who can escalate issues internally as needed [3]. 
> 
> Additionally, PostHog views incidents as learning opportunities and conducts post-mortems to capture insights and improve systems and processes [4]. For self-hosted setups, users are directed to documentation for self-serve support and encouraged to file GitHub issues for any perceived problems, as PostHog does not provide direct support for self-hosted instances [5].

### Q10. What's PostHog's approach to compensation?
- category: `compensation`
- retrieval: HIT (matched: `['compensation']`)
- topic coverage: 100% (hit: `['compensation', 'equity']`, missed: `[]`)
- latency: 5.94s (retrieve 0.75s, generate 5.20s)
- tokens: 836
- top-5 retrieved: `['/handbook/people/compensation', '/handbook/people/compensation', '/handbook/people/compensation', '/handbook/company/culture', '/handbook/people/compensation']`

**Answer:**

> PostHog has a transparent compensation system that includes a salary calculator to help prospective employees understand potential earnings based on role, location, and level. For example, in San Francisco, salaries range from $270,750 to $296,400, with significant equity offered. The company is open to paying beyond these ranges for exceptional talent [1].
> 
> Equity is an important part of PostHog's compensation philosophy. All employees receive share options, which are determined by role, level, and location. The company aims for average equity with favorable terms and options for liquidity through secondary markets [2].
> 
> In terms of severance, PostHog provides generous severance for average performance. Employees with commission or bonus components will receive what they are owed as of their last day. The company has structured notice periods to avoid locking employees into unsuitable roles due to financial reasons, although this may vary based on local laws [3][5].

### Q11. Does PostHog give employees equity?
- category: `compensation`
- retrieval: HIT (matched: `['compensation']`)
- topic coverage: 100% (hit: `['equity', 'options']`, missed: `[]`)
- latency: 4.69s (retrieve 0.77s, generate 3.93s)
- tokens: 1001
- top-5 retrieved: `['/handbook/people/compensation', '/handbook/people/compensation', '/handbook/people/share-options', '/handbook/people/share-options', '/handbook/future']`

**Answer:**

> Yes, PostHog provides employees with equity as part of their compensation. Employees receive share options in the company, which are based on their role, level, and location. The company follows a philosophy of average equity with employee-friendly terms and options for liquidity through secondary sales [1]. 
> 
> Additionally, every employee is eligible for equity refreshes each year, which are grants that range from 18% to 25% of the value of a new grant for their current role, depending on performance [2]. The stock options come with a standard 4-year vesting schedule, including a 1-year cliff [3]. 
> 
> Overall, PostHog aims to ensure that all employees feel invested in the company's success and can share in its financial growth [1], [3].

### Q12. What is PostHog's severance policy?
- category: `compensation`
- retrieval: HIT (matched: `['compensation']`)
- topic coverage: 100% (hit: `['severance']`, missed: `[]`)
- latency: 5.05s (retrieve 0.48s, generate 4.57s)
- tokens: 926
- top-5 retrieved: `['/handbook/people/compensation', '/handbook/people/offboarding', '/handbook/people/compensation', '/handbook/people/hiring-process', '/handbook/people/compensation']`

**Answer:**

> PostHog's severance policy provides that if an employee's offboarding is involuntary due to performance reasons or a change in business needs, they will receive 4 months of pay, provided they have been with the company for at least 3 months (6 months for sales roles) [2]. For employees in Germany who have been with PostHog for at least 6 months, local laws and standard market practices will apply for notice and severance [2]. If an employee has been with the company for less than the required time, they will receive 1 month of pay, and US team members will have their healthcare costs covered through the end of the next calendar month [2].
> 
> In cases of termination due to gross misconduct, the employee may be dismissed without notice [3]. Additionally, if an employee is in a role with a commission/bonus component, they will be paid the amount owed as of their last day at PostHog [3].

### Q13. Is PostHog a remote company?
- category: `remote-work`
- retrieval: HIT (matched: `['culture']`)
- topic coverage: 100% (hit: `['remote']`, missed: `[]`)
- latency: 5.65s (retrieve 0.48s, generate 5.17s)
- tokens: 594
- top-5 retrieved: `['/handbook/company/culture', '/handbook/content/posthog-style-guide', '/handbook/company/diversity', '/handbook/help', '/handbook/company/offsites']`

**Answer:**

> Yes, PostHog is a remote company. It is described as a global company with a distributed team and customers around the world [2].

### Q14. How do PostHog employees get together in person?
- category: `remote-work`
- retrieval: HIT (matched: `['offsites']`)
- topic coverage: 100% (hit: `['offsite']`, missed: `[]`)
- latency: 6.77s (retrieve 0.47s, generate 6.30s)
- tokens: 987
- top-5 retrieved: `['/handbook/company/culture', '/handbook/marketing/events', '/handbook/company/offsites', '/handbook/people/hogpatch-operations', '/handbook/company/offsites']`

**Answer:**

> PostHog employees get together in person through various means:
> 
> 1. **Community Events**: PostHog organizes real-life (IRL) events, having conducted 45 such events in 2025. Employees can participate in these public events, which are listed on the events page [2].
> 
> 2. **Hedge Houses**: PostHog operates two Hedge Houses in the UK, located in Cambridge and London. These houses are designed for small teams to conduct offsites, host in-person onboarding, or hold larger internal events like hackathons. All employees are welcome to use these facilities [5].
> 
> 3. **Hogpatch**: In San Francisco, PostHog has a coworking space called Hogpatch, where teammates in the Bay Area or visiting can work, meet users, gather feedback, or join events hosted in the space. The Office Manager is available on-site during weekdays [4].
> 
> 4. **Offsites**: Employees may also attend infrequent in-person offsites, which are focused on team collaboration. While partners or family cannot join during the offsite dates, employees can extend their trip to include personal time with family [3].

### Q15. How does PostHog approach building its team?
- category: `hiring`
- retrieval: HIT (matched: `['strong-team']`)
- topic coverage: 50% (hit: `['team']`, missed: `['hire']`)
- latency: 4.28s (retrieve 0.53s, generate 3.75s)
- tokens: 936
- top-5 retrieved: `['/handbook/exec/all-hands-topics', '/handbook/company/culture', '/handbook/marketing/open-source-sponsorship', '/handbook/strong-team', '/handbook/company/diversity']`

**Answer:**

> PostHog approaches building its team by focusing on specific principles and values that align with its mission and culture. The company emphasizes hiring individuals who are inspirational and collaborative, seeking those who will contribute to a strong team dynamic and produce their best work [4]. They prioritize direct applications through their website or referrals, rather than advertising on external job boards, as they have found this method yields better candidates [5].
> 
> Additionally, PostHog's culture is seen as a responsibility of the founders and executive team, rather than an HR function, ensuring that the company's values are consistently upheld [5]. They aim to create an enduring company by fostering a culture of communication, feedback, and small team collaboration [1]. Overall, PostHog seeks team members who are committed to the company's mission and who will actively contribute to its growth and success.

### Q16. What does 'wide company with small teams' mean?
- category: `structure`
- retrieval: MISS (matched: `[]`)
- topic coverage: 100% (hit: `['small teams', 'wide']`, missed: `[]`)
- latency: 3.89s (retrieve 0.57s, generate 3.32s)
- tokens: 780
- top-5 retrieved: `['/handbook/company/small-teams', '/handbook/company/culture', '/handbook/company/small-teams', '/handbook/company/small-teams', '/handbook/company/small-teams']`

**Answer:**

> The phrase "wide company with small teams" refers to PostHog's organizational structure, where the company operates with a broad scope or range of activities but is divided into small, autonomous teams. Each small team functions similarly to a startup, consisting of 2-6 members who are responsible for specific areas of the product or company [1][3]. This structure allows for speed and decision-making autonomy, minimizing traditional corporate processes that can slow down operations [2]. Each team has a lead who oversees performance and decision-making, while team members report to their functional leaders rather than a complex hierarchy [5]. This approach aims to empower individuals and foster a culture of ownership and agility within the company [2][3].

### Q17. How does PostHog use GitHub?
- category: `tooling`
- retrieval: HIT (matched: `['github']`)
- topic coverage: 100% (hit: `['github', 'code']`, missed: `[]`)
- latency: 3.73s (retrieve 0.75s, generate 2.98s)
- tokens: 872
- top-5 retrieved: `['/handbook/company/new-to-github', '/handbook/company/new-to-github', '/handbook/company/new-to-github', '/handbook/company/communication', '/handbook/company/new-to-github']`

**Answer:**

> PostHog uses GitHub primarily for communication and collaboration on code. Key features utilized include issues, pull requests, and actions, with a focus on issues and pull requests for most work activities [2]. Each team member can download code from repositories, make changes, and upload those changes back to GitHub, which helps keep everyone in sync [3]. 
> 
> GitHub serves as a central hub for company-wide communication, effectively replacing traditional work email for notifications [4]. To enhance real-time updates, PostHog encourages the use of the GitHub Slack app, allowing team members to subscribe to repositories for notifications about changes [5]. 
> 
> For substantial changes to the website, team members are guided to follow specific instructions for development and are encouraged to seek help if needed [1].

### Q18. How did PostHog get started?
- category: `story`
- retrieval: HIT (matched: `['story']`)
- topic coverage: 50% (hit: `['y combinator']`, missed: `['started']`)
- latency: 4.38s (retrieve 0.55s, generate 3.84s)
- tokens: 1057
- top-5 retrieved: `['/handbook/company/culture', '/handbook/brand/press', '/handbook/marketing/open-source-sponsorship', '/handbook/story', '/handbook/story']`

**Answer:**

> PostHog was founded by James Hawkins and Tim Glaser on January 23, 2020, after they initially worked together on a different startup idea in August 2019 that did not succeed. They recognized the potential of treating growth as an engineering problem and identified a gap in the market for product analytics tools that were not SaaS-based, which often required sending user data to third parties and lacked control over pricing and data access [2][4].
> 
> In February 2020, PostHog entered Y Combinator's Winter 2020 batch. They launched their minimum viable product (MVP) on Hacker News just four weeks after starting to write code, receiving an overwhelmingly positive response with over 300 deployments shortly after launch and surpassing 1,500 stars on GitHub within two weeks [5]. This success indicated to them that they were not just working on a side project, but rather building a significant company that resonated with developers seeking better options [4][5].

### Q19. How does PostHog make users happy?
- category: `customer-focus`
- retrieval: MISS (matched: `[]`)
- topic coverage: 100% (hit: `['users', 'customer']`, missed: `[]`)
- latency: 2.79s (retrieve 0.46s, generate 2.33s)
- tokens: 740
- top-5 retrieved: `['/handbook/brand/style-guide', '/handbook/company/culture', '/handbook', '/handbook/how-we-get-users', '/handbook/brand/press']`

**Answer:**

> PostHog makes users happy by focusing on the developer experience and building products that align with their ideal customer profile. The company aims to earn the trust of developers by providing a human, honest, and thoughtfully built experience, avoiding the typical polished corporate branding that developers often distrust [1][4]. This approach is reflected in all aspects of the user experience, from the homepage to documentation and support conversations [1]. By optimizing for developer needs and preferences, PostHog creates a product that resonates with its users, contributing to their overall satisfaction.

### Q20. How does career progression work at PostHog?
- category: `people`
- retrieval: HIT (matched: `['career-progression']`)
- topic coverage: 100% (hit: `['career', 'progression']`, missed: `[]`)
- latency: 3.85s (retrieve 0.58s, generate 3.28s)
- tokens: 815
- top-5 retrieved: `['/handbook/company/culture', '/handbook/people/career-progression', '/handbook/help', '/handbook/people/career-progression', '/handbook/growth/sales/new-hire-onboarding']`

**Answer:**

> Career progression at PostHog is primarily driven by understanding and aligning with the company's and team's objectives. Employees are encouraged to ship work quickly, give and receive direct feedback, and proactively address problems. Success in career advancement is linked to the company's overall performance; promotions and pay raises are easier to justify when the company is thriving [2]. 
> 
> Additionally, a caring attitude towards work, the team, and users is essential. Focusing solely on personal interests or just the team without considering user needs can hinder progression. A consistent commitment to these values is believed to lead to career advancement [4]. 
> 
> Being part of a successful early-stage company can also provide significant career opportunities, as employees can leverage their experiences when seeking future roles, especially after an IPO [4].
