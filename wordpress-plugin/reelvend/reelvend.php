<?php
/**
 * Plugin Name:       Reelvend Connector
 * Plugin URI:        https://reelvend.com/woocommerce
 * Description:        Generate multilingual shoppable videos for your WooCommerce products with Reelvend (external SaaS). Pick a product, click generate, get TikTok/Amazon-ready videos.
 * Version:           0.1.0
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Reelvend
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       reelvend
 *
 * External service notice: this plugin sends product title, category and image URLs
 * to the Reelvend API (https://api.reelvend.com) to generate videos, using the API
 * token you provide. See https://reelvend.com/terms and https://reelvend.com/privacy.
 */

if (!defined('ABSPATH')) {
    exit; // No direct access.
}

define('REELVEND_VERSION', '0.1.0');
define('REELVEND_DIR', plugin_dir_path(__FILE__));

require_once REELVEND_DIR . 'includes/class-reelvend-client.php';
require_once REELVEND_DIR . 'includes/class-reelvend-admin.php';

add_action('plugins_loaded', function () {
    if (is_admin()) {
        new Reelvend_Admin();
    }
});
