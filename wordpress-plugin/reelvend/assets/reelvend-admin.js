/* Reelvend admin: trigger generation and render result links. */
jQuery(function ($) {
  $('#reelvend-generate').on('click', function () {
    var btn = $(this), box = $('#reelvend-result');
    btn.prop('disabled', true).text('Generating...');
    box.html('');
    $.post(ReelvendCfg.ajaxUrl, {
      action: 'reelvend_generate',
      nonce: ReelvendCfg.nonce,
      product_id: btn.data('product')
    }).done(function (resp) {
      if (!resp || !resp.success) {
        box.html('<p style="color:#b32d2e">' + ((resp && resp.data && resp.data.message) || 'Error') + '</p>');
      } else {
        var vids = (resp.data && resp.data.videos) || [];
        var html = '<p>Done. ' + vids.length + ' video(s):</p><ul>';
        vids.forEach(function (v) {
          html += '<li>' + v.language + ' ' + v.ratio +
                  ' <a href="' + v.download_url + '" target="_blank" rel="noopener">open</a></li>';
        });
        box.html(html + '</ul>');
      }
    }).fail(function (x) {
      box.html('<p style="color:#b32d2e">Request failed (' + x.status + ')</p>');
    }).always(function () {
      btn.prop('disabled', false).text('Generate with Reelvend');
    });
  });
});
