````{=html}
<div class="topic-grid">
<%
const topics = new Map();
for (const item of items) {
  if (!topics.has(item.topic)) topics.set(item.topic, []);
  topics.get(item.topic).push(item);
}
const orderedTopics = [...topics.entries()].sort((a, b) =>
  Number(a[1][0]['topic-order']) - Number(b[1][0]['topic-order'])
);
for (const [topic, posts] of orderedTopics) {
  posts.sort((a, b) => Number(a.order) - Number(b.order));
%>
<section class="topic-card">
  <h3><%= topic %></h3>
  <% if (posts[0]['topic-description']) { %>
  <p><%= posts[0]['topic-description'] %></p>
  <% } %>
  <ol>
    <% for (const post of posts) { %>
    <li><a href="<%- post.path %>"><%= post.title %></a></li>
    <% } %>
  </ol>
</section>
<% } %>
</div>
````
