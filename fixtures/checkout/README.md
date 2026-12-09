# Checkout fixture

This intentionally defective Python repository is bundled as inspectable demo input.
It is not a completed repair or a recorded test result.

Reported issue: a 10% coupon on a 200.00 basket produces 190.00 instead of 180.00.
Expected: percentage discounts scale with subtotal; empty baskets remain zero.

The test file contains objective regression expectations. OMNIS must execute these
only inside its sandbox runner. Until that runner exists, all test results remain
NOT_RUN. A patch that fixes one basket but breaks the empty-basket case is a useful
rejected-repair scenario.
