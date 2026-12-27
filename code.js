// C++ snippets for code mode — classic competitive programming pieces.
// Indent with 4 spaces; blank lines are ignored.
module.exports = [
`#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    cin >> t;
    while (t--) {
        solve();
    }
    return 0;
}`,

`long long gcd(long long a, long long b) {
    return b == 0 ? a : gcd(b, a % b);
}`,

`long long binpow(long long a, long long b, long long m) {
    long long res = 1;
    a %= m;
    while (b > 0) {
        if (b & 1) res = res * a % m;
        a = a * a % m;
        b >>= 1;
    }
    return res;
}`,

`vector<bool> is_prime(n + 1, true);
is_prime[0] = is_prime[1] = false;
for (int i = 2; i * i <= n; i++) {
    if (!is_prime[i]) continue;
    for (int j = i * i; j <= n; j += i)
        is_prime[j] = false;
}`,

`int lo = 0, hi = n - 1, ans = -1;
while (lo <= hi) {
    int mid = lo + (hi - lo) / 2;
    if (check(mid)) {
        ans = mid;
        hi = mid - 1;
    } else {
        lo = mid + 1;
    }
}`,

`vector<long long> pre(n + 1, 0);
for (int i = 0; i < n; i++)
    pre[i + 1] = pre[i] + a[i];
// sum of a[l..r]
long long s = pre[r + 1] - pre[l];`,

`struct DSU {
    vector<int> p, sz;
    DSU(int n) : p(n), sz(n, 1) {
        iota(p.begin(), p.end(), 0);
    }
    int find(int x) {
        return p[x] == x ? x : p[x] = find(p[x]);
    }
    bool unite(int a, int b) {
        a = find(a), b = find(b);
        if (a == b) return false;
        if (sz[a] < sz[b]) swap(a, b);
        p[b] = a;
        sz[a] += sz[b];
        return true;
    }
};`,

`vector<int> dist(n, -1);
queue<int> q;
dist[s] = 0;
q.push(s);
while (!q.empty()) {
    int v = q.front();
    q.pop();
    for (int u : adj[v]) {
        if (dist[u] == -1) {
            dist[u] = dist[v] + 1;
            q.push(u);
        }
    }
}`,

`vector<vector<int>> adj(n);
vector<bool> vis(n, false);
void dfs(int v) {
    vis[v] = true;
    for (int u : adj[v])
        if (!vis[u]) dfs(u);
}`,

`struct Fenwick {
    int n;
    vector<long long> t;
    Fenwick(int n) : n(n), t(n + 1, 0) {}
    void add(int i, long long x) {
        for (; i <= n; i += i & -i) t[i] += x;
    }
    long long sum(int i) {
        long long s = 0;
        for (; i > 0; i -= i & -i) s += t[i];
        return s;
    }
};`,

`vector<long long> tree(4 * n);
void build(vector<int>& a, int v, int l, int r) {
    if (l == r) {
        tree[v] = a[l];
        return;
    }
    int m = (l + r) / 2;
    build(a, 2 * v, l, m);
    build(a, 2 * v + 1, m + 1, r);
    tree[v] = tree[2 * v] + tree[2 * v + 1];
}
long long query(int v, int l, int r, int ql, int qr) {
    if (qr < l || r < ql) return 0;
    if (ql <= l && r <= qr) return tree[v];
    int m = (l + r) / 2;
    return query(2 * v, l, m, ql, qr)
        + query(2 * v + 1, m + 1, r, ql, qr);
}`,

`vector<long long> d(n, LLONG_MAX);
priority_queue<pair<long long, int>,
    vector<pair<long long, int>>, greater<>> pq;
d[s] = 0;
pq.push({0, s});
while (!pq.empty()) {
    auto [dv, v] = pq.top();
    pq.pop();
    if (dv != d[v]) continue;
    for (auto [u, w] : adj[v]) {
        if (d[v] + w < d[u]) {
            d[u] = d[v] + w;
            pq.push({d[u], u});
        }
    }
}`,

`vector<pair<int, int>> v(n);
for (auto& [x, y] : v) cin >> x >> y;
sort(v.begin(), v.end(), [](auto& a, auto& b) {
    if (a.first != b.first) return a.first < b.first;
    return a.second > b.second;
});`,

`int best = 0;
long long cur = 0;
for (int l = 0, r = 0; r < n; r++) {
    cur += a[r];
    while (cur > k) cur -= a[l++];
    best = max(best, r - l + 1);
}
cout << best << '\\n';`,

`vector<int> dp;
for (int x : a) {
    auto it = lower_bound(dp.begin(), dp.end(), x);
    if (it == dp.end()) dp.push_back(x);
    else *it = x;
}
cout << dp.size() << '\\n';`,

`vector<long long> dp(W + 1, 0);
for (int i = 0; i < n; i++)
    for (int j = W; j >= w[i]; j--)
        dp[j] = max(dp[j], dp[j - w[i]] + val[i]);`,

`int n;
cin >> n;
vector<int> a(n);
for (auto& x : a) cin >> x;
long long sum = accumulate(a.begin(), a.end(), 0LL);
int mx = *max_element(a.begin(), a.end());`,
];
