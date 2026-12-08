# Rails: include in ApplicationController. Same rules as scripts/attribution.py.
module Attribution
  extend ActiveSupport::Concern

  UTM = { "utm_source" => "s", "utm_medium" => "m", "utm_campaign" => "c", "utm_content" => "ct", "utm_term" => "t", "utm_id" => "id" }.freeze
  CLICK_IDS = %w[gclid gbraid wbraid fbclid li_fat_id rdt_cid twclid msclkid ttclid].freeze
  FALLBACK = %w[ref via source].freeze
  OWN_HOSTS = %w[example.com www.example.com].freeze

  included do
    before_action :capture_attribution, if: -> { request.get? }
  end

  def ogtm_first
    decode_touch(cookies[:ogtm_ft])
  end

  def ogtm_last
    decode_touch(cookies[:ogtm_lt])
  end

  private

  def capture_attribution
    touch = touch_from_request
    return unless touch && consent_allows?
    opts = { domain: ".example.com", path: "/", expires: 180.days, same_site: :lax, httponly: true, secure: true }
    cookies[:ogtm_ft] = opts.merge(value: encode_touch(touch)) unless cookies[:ogtm_ft]
    cookies[:ogtm_lt] = opts.merge(value: encode_touch(touch))
  end

  def touch_from_request
    t = {}
    UTM.each { |p, k| t[k] = params[p].to_s.strip.downcase[0, 100] if params[p].present? }
    clicks = {}
    CLICK_IDS.each { |p| clicks[p] = params[p].to_s.strip[0, 100] if params[p].present? }
    t["k"] = clicks if clicks.any?
    if t["s"].nil?
      found = FALLBACK.find { |p| params[p].present? }
      if found
        t["s"] = params[found].to_s.downcase
        t["m"] ||= "referral"
      end
    end
    add_referrer(t)
    return nil if t.empty?
    t.merge("l" => request.path, "at" => Time.now.utc.strftime("%Y-%m-%dT%H:%M:%SZ"))
  end

  def add_referrer(t)
    return if request.referer.blank?
    ref = begin
      URI.parse(request.referer)
    rescue URI::InvalidURIError
      nil
    end
    return if ref.nil? || ref.host.nil? || OWN_HOSTS.include?(ref.host)
    t["r"] = "#{ref.scheme}://#{ref.host}"
    return unless t["s"].nil?
    t["s"] = ref.host.sub(/\Awww\./, "")
    t["m"] = "referral"
  end

  def consent_allows?
    cookies[:consent] == "accepted"
  end

  def encode_touch(t)
    Base64.urlsafe_encode64(t.sort.to_h.to_json, padding: false)
  end

  def decode_touch(value)
    return nil if value.blank?
    JSON.parse(Base64.urlsafe_decode64(value + "=" * ((4 - value.length % 4) % 4)))
  rescue ArgumentError, JSON::ParserError
    nil
  end
end
