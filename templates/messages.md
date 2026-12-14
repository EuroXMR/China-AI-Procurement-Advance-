# Supplier message templates

Placeholders come from `config/profile.json`: {{name}} {{title}} {{brand}} {{email}} {{website}}.
Adapt each message to the conversation (CLAUDE.md §6). Keep one clear request per message.

## Opening enquiry (email or chat)
Hello {{supplier_contact}},
We are evaluating manufacturers for the {{market}} market and are interested in your {{model_or_listing}}.
Please confirm whether you are the manufacturer, and send your best price for {{qty}} {{sample_or_units}} quoted EXW and DAP {{destination}} separately, with the spec or test data for the actual unit, kit contents, lead time, warranty, payment terms and price breaks for {{tiers}}.
If the sample meets our requirements and the commercial terms are competitive, we may consider a larger order.
{{name}}, {{title}}, {{brand}}, {{email}}, {{website}}

## Sample price
Your sample price is higher than we can justify for an initial evaluation. Can you offer a sample at factory cost, or credit the sample fee against a future qualifying order? We can arrange and pay for shipping separately.

## Counteroffer (only with genuine competing data)
Thank you. The current offer is not competitive against the alternatives we are reviewing for an equivalent specification. Please check internally and send your best workable price, with the exact specification and the accessories included.

## Grade / cosmetic discount
We can accept {{acceptable_grade}} provided {{critical_requirement}}. Please quote that grade, as it should be priced below the standard grade.

## Freight
Please quote DAP {{destination}} with the carrier you would use. Alternatively, we can use our own forwarder if you quote FOB {{port}}.

## Follow-up
Hello. Following up on the quotation. Can you improve the sample price and shipping terms?

## Moving a marketplace chat to email
To speed up the quotation, please send your best price, MOQ, sample terms and shipping to {{destination}} to {{email}}.
