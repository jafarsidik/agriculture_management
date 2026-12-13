frappe.pages['agriculture-docs'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Dokumentasi Agriculture Management',
		single_column: true,
	});

	let html = '';
	try {
		html = frappe.render_template('agriculture_docs', {});
	} catch (e) {
		html =
			(frappe.templates && frappe.templates['agriculture_docs']) ||
			'<p>Dokumentasi belum tersedia.</p>';
	}

	const $body = $(page.body);
	$body.html(html);

	const $links = $body.find('.docs-nav a[data-target]');
	function setActive(id) {
		$links.each(function () {
			$(this).toggleClass('active', this.dataset.target === id);
		});
	}

	$links.on('click', function (event) {
		event.preventDefault();
		const id = this.dataset.target;
		const el = $body.find('#' + id)[0];
		if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
		setActive(id);
	});

	const $headings = $body.find('.docs-content h2[id]');
	if ($headings.length) {
		setActive($headings[0].id);
		if ('IntersectionObserver' in window) {
			const observer = new IntersectionObserver(
				(entries) => {
					const visible = entries
						.filter((entry) => entry.isIntersecting)
						.sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
					if (visible.length) setActive(visible[0].target.id);
				},
				{ root: null, rootMargin: '-15% 0px -70% 0px', threshold: 0 },
			);
			$headings.each(function () {
				observer.observe(this);
			});
		}
	}
};