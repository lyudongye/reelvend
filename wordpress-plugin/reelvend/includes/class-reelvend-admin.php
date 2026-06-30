<?php
/**
 * Admin UI: settings page (API base + token) and a product meta box with a
 * "Generate with Reelvend" button. Uses admin-ajax + nonce + capability checks.
 */

if (!defined('ABSPATH')) {
    exit;
}

class Reelvend_Admin {

    public function __construct() {
        add_action('admin_menu', array($this, 'settings_menu'));
        add_action('admin_init', array($this, 'register_settings'));
        add_action('add_meta_boxes', array($this, 'add_metabox'));
        add_action('wp_ajax_reelvend_generate', array($this, 'ajax_generate'));
        add_action('admin_enqueue_scripts', array($this, 'enqueue'));
    }

    /* ----- Settings ----- */

    public function settings_menu() {
        add_options_page(
            __('Reelvend', 'reelvend'),
            __('Reelvend', 'reelvend'),
            'manage_options',
            'reelvend',
            array($this, 'settings_page')
        );
    }

    public function register_settings() {
        register_setting('reelvend', 'reelvend_api_base', array('sanitize_callback' => 'esc_url_raw'));
        register_setting('reelvend', 'reelvend_api_token', array('sanitize_callback' => 'sanitize_text_field'));
        register_setting('reelvend', 'reelvend_market', array('sanitize_callback' => 'sanitize_text_field'));
        register_setting('reelvend', 'reelvend_languages', array('sanitize_callback' => 'sanitize_text_field'));
    }

    public function settings_page() {
        if (!current_user_can('manage_options')) {
            return;
        }
        ?>
        <div class="wrap">
            <h1><?php esc_html_e('Reelvend Connector', 'reelvend'); ?></h1>
            <p><?php esc_html_e('Generates videos via the Reelvend API (external service). Product title, category and image URLs are sent to Reelvend.', 'reelvend'); ?></p>
            <form method="post" action="options.php">
                <?php settings_fields('reelvend'); ?>
                <table class="form-table">
                    <tr><th><?php esc_html_e('API base', 'reelvend'); ?></th>
                        <td><input type="url" name="reelvend_api_base" class="regular-text"
                            value="<?php echo esc_attr(get_option('reelvend_api_base', 'https://api.reelvend.com')); ?>"></td></tr>
                    <tr><th><?php esc_html_e('API token', 'reelvend'); ?></th>
                        <td><input type="password" name="reelvend_api_token" class="regular-text"
                            value="<?php echo esc_attr(get_option('reelvend_api_token', '')); ?>"></td></tr>
                    <tr><th><?php esc_html_e('Target market', 'reelvend'); ?></th>
                        <td><input type="text" name="reelvend_market" class="small-text"
                            value="<?php echo esc_attr(get_option('reelvend_market', 'US')); ?>"></td></tr>
                    <tr><th><?php esc_html_e('Languages (comma)', 'reelvend'); ?></th>
                        <td><input type="text" name="reelvend_languages" class="regular-text"
                            value="<?php echo esc_attr(get_option('reelvend_languages', 'en')); ?>"></td></tr>
                </table>
                <?php submit_button(); ?>
            </form>
        </div>
        <?php
    }

    /* ----- Product meta box ----- */

    public function add_metabox() {
        add_meta_box('reelvend_box', __('Reelvend video', 'reelvend'),
            array($this, 'render_metabox'), 'product', 'side', 'default');
    }

    public function render_metabox($post) {
        wp_nonce_field('reelvend_generate', 'reelvend_nonce');
        echo '<p>' . esc_html__('Generate a shoppable video from this product.', 'reelvend') . '</p>';
        echo '<button type="button" class="button button-primary" id="reelvend-generate" data-product="'
            . esc_attr($post->ID) . '">' . esc_html__('Generate with Reelvend', 'reelvend') . '</button>';
        echo '<div id="reelvend-result" style="margin-top:10px"></div>';
    }

    public function enqueue($hook) {
        if ($hook !== 'post.php' && $hook !== 'post-new.php' && $hook !== 'settings_page_reelvend') {
            return;
        }
        wp_enqueue_script('reelvend-admin', plugins_url('assets/reelvend-admin.js', dirname(__FILE__)),
            array('jquery'), REELVEND_VERSION, true);
        wp_localize_script('reelvend-admin', 'ReelvendCfg', array(
            'ajaxUrl' => admin_url('admin-ajax.php'),
            'nonce'   => wp_create_nonce('reelvend_generate'),
        ));
    }

    /* ----- AJAX: forward to Reelvend ----- */

    public function ajax_generate() {
        check_ajax_referer('reelvend_generate', 'nonce');
        if (!current_user_can('edit_products')) {
            wp_send_json_error(array('message' => __('Permission denied', 'reelvend')), 403);
        }
        $product_id = isset($_POST['product_id']) ? absint($_POST['product_id']) : 0;
        $product = $product_id ? wc_get_product($product_id) : null;
        if (!$product) {
            wp_send_json_error(array('message' => __('Product not found', 'reelvend')), 404);
        }

        $image_ids = array_merge(array($product->get_image_id()), $product->get_gallery_image_ids());
        $image_urls = array();
        foreach (array_filter($image_ids) as $iid) {
            $u = wp_get_attachment_url($iid);
            if ($u) {
                $image_urls[] = esc_url_raw($u);
            }
        }

        $client = new Reelvend_Client(
            get_option('reelvend_api_base', 'https://api.reelvend.com'),
            get_option('reelvend_api_token', '')
        );
        $langs = array_filter(array_map('trim',
            explode(',', get_option('reelvend_languages', 'en'))));
        $res = $client->quick_generate(array(
            'title'         => $product->get_name(),
            'category'      => wc_get_product_category_list($product_id) ? wp_strip_all_tags(wc_get_product_category_list($product_id)) : '',
            'image_urls'    => $image_urls,
            'target_market' => get_option('reelvend_market', 'US'),
            'platform'      => 'shopify',
            'languages'     => array_values($langs ? $langs : array('en')),
        ));

        if (is_wp_error($res)) {
            wp_send_json_error(array('message' => $res->get_error_message()), 400);
        }
        wp_send_json_success($res);
    }
}
