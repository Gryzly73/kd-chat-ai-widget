const path = require("path");
const HtmlWebpackPlugin = require("html-webpack-plugin");
const CopyWebpackPlugin = require("copy-webpack-plugin");
const webpack = require("webpack");

module.exports = {
  entry: "./src/widget.js",
  mode: "production",
  output: {
    path: path.resolve(__dirname, "dist"),
    filename: "chat-widget.js",
    library: "ChatAIWidget",
    libraryTarget: "umd",
    globalObject: "this",
    clean: true,
  },
  module: {
    rules: [
      {
        test: /\.(js|jsx)$/,
        exclude: /node_modules/,
        use: {
          loader: "babel-loader",
          options: {
            presets: [
              [
                "@babel/preset-env",
                { targets: { browsers: ["> 1%", "last 2 versions"] } },
              ],
              ["@babel/preset-react", { runtime: "automatic" }],
            ],
          },
        },
      },
      {
        test: /\.css$/,
        use: ["style-loader", "css-loader"],
      },
      {
        test: /\.(png|jpe?g|gif|webp|avif)$/i,
        type: "asset/resource",
        generator: {
          filename: "assets/images/[name].[hash][ext]",
        },
      },
      {
        test: /\.svg$/i,
        type: "asset/resource",
        generator: {
          filename: "assets/icons/[name].[hash][ext]",
        },
      },
    ],
  },
  resolve: {
    extensions: [".js", ".jsx"],
  },
  externals: {
    // Don't bundle React if it's already available globally
    // react: 'React',
    // 'react-dom': 'ReactDOM'
  },
  optimization: {
    minimize: true,
  },
  plugins: [
    new webpack.ProvidePlugin({
      process: "process/browser",
    }),
    new webpack.DefinePlugin({
      "process.env.REACT_APP_BACKEND_URL_WS": JSON.stringify(
        process.env.REACT_APP_BACKEND_URL_WS || ""
      ),
      "process.env.REACT_APP_BACKEND_URL_WSS": JSON.stringify(
        process.env.REACT_APP_BACKEND_URL_WSS || ""
      ),
    }),
    new CopyWebpackPlugin({
      patterns: [
        {
          from: path.resolve(__dirname, "public/widget-demo.html"),
          to: "index.html",
        },
      ],
    }),
  ],
};
