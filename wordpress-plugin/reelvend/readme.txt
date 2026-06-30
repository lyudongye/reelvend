=== Reelvend Connector ===
Contributors: reelvend
Tags: woocommerce, video, marketing, ai, product video
Requires at least: 6.0
Tested up to: 6.7
Requires PHP: 7.4
Stable tag: 0.1.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Generate multilingual shoppable videos for your WooCommerce products with Reelvend.

== Description ==

Reelvend Connector lets you turn a WooCommerce product into ready-to-run shoppable
short videos (TikTok/Amazon ratios) without filming. Pick a product, click
"Generate with Reelvend", and get multilingual videos back.

Generation is performed by Reelvend, an external SaaS. You need a Reelvend account
and API token (enter it under Settings -> Reelvend).

== External service ==

This plugin connects to the Reelvend API to generate videos. When you click
generate, the plugin sends the product's title, category and image URLs, together
with your API token, to https://api.reelvend.com . Videos are produced and stored
by Reelvend and returned as links.

- Terms of Use: https://reelvend.com/terms
- Privacy Policy: https://reelvend.com/privacy

No data is sent until you configure a token and explicitly click generate.

== Installation ==

1. Upload the plugin to /wp-content/plugins/ or install the zip from Plugins -> Add New.
2. Activate it.
3. Go to Settings -> Reelvend and enter your API base, token, market and languages.
4. Edit any product and use the "Reelvend video" box to generate.

== Frequently Asked Questions ==

= Do I need a Reelvend account? =
Yes. The plugin is a free connector; generation and billing happen in your Reelvend account.

= Does it work without WooCommerce? =
The product button requires WooCommerce. Settings work on any WordPress site.

== Changelog ==

= 0.1.0 =
* Initial connector: settings page + product generate button via Reelvend API.
